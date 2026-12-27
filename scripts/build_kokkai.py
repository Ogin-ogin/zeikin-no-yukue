"""data/raw/kokkai の元ページから data/kokkai.json をつくる。python -X utf8 scripts/build_kokkai.py"""
import collections, glob, hashlib, json, os, re
import fetch_kokkai as F
R, RAW = F.R, F.RAW
SHU = {'自民': '自由民主党・無所属の会', '中道': '中道', '維新': '日本維新の会', '国民': '国民民主党・無所属クラブ', '参政': '参政党', 'みらい': 'チームみらい', '無': '無所属', '共産': '日本共産党', '志士': '志士の会'}
SAN = {'自民': '自由民主党・無所属の会', '立憲': '立憲民主・無所属', '民主': '国民民主党・新緑風会', '公明': '公明党', '維新': '日本維新の会', '参政': '参政党', '無所属': '各派に属しない議員', '共産': '日本共産党', 'い党': 'いのちの党', 'みら': 'チームみらい・無所属の会', '沖縄': '沖縄の風', '保守': '日本保守党', '社民': '社会民主党'}
key = lambda s: re.sub(r'\s', '', s)
rd = lambda p: F.dec(open(p, 'rb').read())
txt = lambda s: re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', s)).strip()


def day(s):
    m = re.search(r'令和\s*(\d+)年\s*(\d+)月\s*(\d+)日', s)
    return f'{2018 + int(m[1])}-{int(m[2]):02}-{int(m[3]):02}' if m else None


def members():
    o = []
    for m in F.roster():
        shu = m['house'] == '衆議院'
        # 衆議院の公式番号は名簿が変わるとずれるので、名前からつくる
        m['id'] = ('shu-' + hashlib.sha256(key(m['name'] + m['kana']).encode()).hexdigest()[:8]) if shu else 'san-' + m['pid']
        m['group'] = (SHU if shu else SAN)[m['group']]
        m['block'] = m['zone'].startswith('（比）') or m['zone'] == '比例'
        m['zone'] = m['zone'].replace('（比）', '')
        t = re.match(r'(\d+)(?:（参(\d+)）)?', m.get('terms', ''))
        if t:
            m['terms'], m['terms_san'] = int(t[1]), int(t[2] or 0)
        else:
            m['until'] = day(m['until'])
        j = json.load(open(f"{RAW}/said-{m['house'][0]}{m['pid']}.json", encoding='utf-8'))
        r = (j.get('speechRecord') or [{}])[0]
        m['_said'] = (j['numberOfRecords'], r.get('speaker'), r.get('speakerYomi'), r.get('date'))
        del m['pid']
        o.append(m)
    return o


def votes():
    """参議院本会議の、議員ごとの投票。"""
    o = []
    for p in sorted(glob.glob(RAW + '/vote-*.html')):
        s, vid = rd(p), os.path.basename(p)[5:-5]
        kai = vid[:3]
        y, m, d = re.search(r'(\d{4})年\s*(\d+)月\s*(\d+)日', s).groups()
        yes, no = map(int, re.search(r'賛成票\s*(\d+)\s*反対票\s*(\d+)', txt(re.search(r'(?s)<h3 class="tohyosousu">.*?</h3>', s)[0])).groups())
        gs, who = [], {}
        for g, a, b, li in re.findall(r'(?s)<h4 class="party">(.*?)\(\s*\d+名\)</h4>.*?賛成票\s*(\d+)\s*反対票\s*(\d+)</dt>(.*?)</dl>', s):
            x = re.findall(r'(?s)<li class="giin">(.*?)<span class="names">(.*?)</span>', li)
            r = {key(n): '賛成' if '賛成' in v else '反対' if '反対' in v else '投票なし' for v, n in x}
            c = collections.Counter(r.values())
            assert (c['賛成'], c['反対']) == (int(a), int(b)), (vid, g, c, a, b)
            who.update(r)
            gs.append([txt(g), int(a), int(b), c['投票なし']])
        assert (sum(g[1] for g in gs), sum(g[2] for g in gs)) == (yes, no), vid
        o.append(dict(id=vid, kai=int(kai), date=f'{y}-{int(m):02}-{int(d):02}', title=re.sub(r'^日程第[０-９\d]+\s*', '', txt(re.search(r'(?s)案件名：</dt>\s*<dd>(.*?)</dd>', s)[1])), yes=yes, no=no, groups=gs, url=F.A + f'touhyoulist/{kai}/{vid}.htm', _who=who))
    return sorted(o, key=lambda v: (v['date'], v['id']), reverse=True)


def bills():
    """衆議院本会議の、会派ごとの態度。"""
    o = []
    for p in glob.glob(RAW + '/keika-*.html'):
        s = rd(p)
        f = {txt(a): txt(b) for a, b in re.findall(r'(?is)<tr[^>]*>\s*<t[dh][^>]*>(.*?)</t[dh]>\s*<t[dh][^>]*>(.*?)</t[dh]>', s)}
        yes, no = ([x.strip() for x in f.get(f'衆議院審議時{k}会派', '').split(';') if x.strip()] for k in ('賛成', '反対'))
        fin = f.get('衆議院審議終了年月日／衆議院審議結果', '')
        if not yes and not no or not day(fin):
            continue
        sr, kf = f.get('参議院審議終了年月日／参議院審議結果', ''), f.get('公布年月日／法律番号', '')
        o.append(dict(san=sr.split('／')[-1].strip() if day(sr) else '', koufu=day(kf) or '', id=os.path.basename(p)[6:-5], date=day(fin), title=f['議案件名'], kind=f['議案種類'], result=fin.split('／')[-1].strip(), yes=yes, no=no, url=F.G + 'keika/' + os.path.basename(p)[6:-5] + '.htm', taido=f.get('衆議院審議時会派態度', '')))
    return sorted(o, key=lambda b: (b['date'], b['id']), reverse=True)


if __name__ == '__main__':
    ms, vs, bs = members(), votes(), bills()
    assert len({m['id'] for m in ms}) == len(ms)
    san = {key(m['name']): m for m in ms if m['house'] == '参議院'}
    seen = set()
    for v in vs:
        w = v.pop('_who')
        seen |= set(w)
        # 名簿の順に並べた1文字ずつの記録。a=賛成 h=反対 n=投票なし -=名簿にない
        v['by'] = ''.join({'賛成': 'a', '反対': 'h', '投票なし': 'n', None: '-'}[w.get(k)] for k in san)
    print('参議院 名簿だけ', set(san) - seen, '投票だけ', seen - set(san))
    print('賛否', len(vs), collections.Counter(v['kai'] for v in vs), '衆議院の議案', len(bs), bs[0]['date'], bs[-1]['date'], collections.Counter(b['result'] for b in bs), collections.Counter(b['kind'] for b in bs))
    print('会派名', collections.Counter(g for b in bs for g in b['yes'] + b['no']) , set(g[0] for v in vs for g in v['groups']) - set(SAN.values()))
    bad = [(m['name'], m['kana'], m['_said']) for m in ms if m['_said'][0] == 0 or m['_said'][1] != key(m['name'])]
    print('発言なし・名前ちがい', len(bad), bad[:60])
    ky = [(m['name'], m['kana'], m['_said'][2]) for m in ms if m['_said'][2] and key(m['kana']) != key(m['_said'][2])]
    print('読みちがい', len(ky), ky[:20])
    print('古い', [(m['name'], m['_said'][3]) for m in ms if m['_said'][3] and m['_said'][3] < '2026-02-08'][:40])
    # やさしい題名。説明は data/manual/kokkai_yasashii.json に手で書く。無い議案はサイトで元の題名が出る
    ya = json.load(open(R + '/data/manual/kokkai_yasashii.json', encoding='utf-8'))
    for x in vs + bs:
        t = key(re.sub(r'（[^（）]*(?:提出|送付|発議)[^（）]*）$', '', x['title']))
        t = x['id'] if x['id'] in ya else t  # 同じ題名の別の案は、議案の番号で書き分ける
        if t in ya:
            x['easy'], x['about'] = ya[t]
        else:
            print('説明がない', t)
    for m in ms:
        del m['_said']
    json.dump(dict(checked='2026-12-24', roster=dict(shu='2026-09-28', san='2026-12-23'), members=ms, votes=vs, bills=bs), open(R + '/data/kokkai.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    print(os.path.getsize(R + '/data/kokkai.json'))
