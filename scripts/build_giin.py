"""data/raw/giin/ に保存した東京・神奈川・大阪の公式ページから data/giin/<県>.json を作る。
連絡先(住所・電話)は読み取らない。人数や件数が公式の数と合わなければ止まる。
使い方: python -X utf8 scripts/build_giin.py"""
import glob, html, json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from questions import norm
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = R + '/data/raw/giin/'
T, K, O = 'https://www.gikai.metro.tokyo.lg.jp', 'https://www.pref.kanagawa.jp', 'https://www.pref.osaka.lg.jp'
nk = lambda s: unicodedata.normalize('NFKC', s)


def rd(p):
    s = open(W + p + '.html', encoding='utf-8', errors='replace').read()
    return re.sub(r'(?s)<script.*?</script>|<!--.*?-->', '', s)


def t(x, sep=' '):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', sep, x)).replace('\u200b', '')).strip()


def nm(x):
    return re.sub(r'\s+', ' ', nk(t(x, ''))).strip()


def era(s):
    m = re.search(r'(平成|令和)(元|\d+)年', nk(s))
    return (1988 if m[1] == '平成' else 2018) + (1 if m[2] == '元' else int(m[2]))


def link(ms, qs, alias={}):
    """質問の氏名を名簿につなぐ。議員でなくなった人は member なし。"""
    ix = {norm(m['name']): m['id'] for m in ms}
    for q in qs:
        n = norm(q['name'])
        q['member'] = ix.get(n) or ix.get(alias.get(n))
    qs.sort(key=lambda q: q['date'], reverse=True)
    return qs


def tokyo():
    s, ms, seats = rd('tokyo/zone'), [], {}
    for h, b in re.findall(r'(?s)<h4 id="area\d+">(.*?)</h4>(.*?)</ul>', s):
        d, n = re.match(r'(.+?)\(定数(\d+)\)', nk(t(h))).groups()
        seats[d] = int(n)
        for i, a in re.findall(r'href="(num\d+)\.html"[^>]*>(.*?)</a>', b):
            p = rd('tokyo/m-' + i)
            f = {k: v for k, v in re.findall(r'(?s)<th scope="row">(.*?)</th><td>(.*?)</td>', p)}
            name, kana = re.search(r'<h3 class="tertiary">(.*?)（(.*?)）', p).groups()
            ms.append(dict(id=i, name=nm(name), kana=nm(kana), group=t(f['会派']), district=d, terms=int(re.search(r'都議(\d+)期', nk(f['期数']))[1]),
                           posts=[x for x in (t(y) for y in re.split(r'<br\s*/?>', f['所属委員会'])) if x], url=f'{T}/membership/{i}.html'))
    qs, bad = [], []
    for p in sorted(glob.glob(W + 'tokyo/r????-report??.html')):
        y, rep = re.search(r'r(\d{4})-(report\d+)\.html$', p).groups()
        s = rd(f'tokyo/r{y}-{rep}')
        x = nk(t(s, ''))
        m = re.search(r'今回は(\d+)月(\d+)日の(代表質問及び一般質問|代表質問|一般質問)', x)
        d = f'{y}-{int(m[1]):02d}-{int(m[2]):02d}'
        if d < '2023-06':
            continue
        kind = m[3].replace('及び', '・')  # 2025年6月は、どちらの質問かを分けずに載っている
        for u, a in re.findall(r'(?s)href="(\d+)\.html"[^>]*>(.*?)</a>', s):
            g = re.match(r'(.+?)\s*[(](.+)[)]$', nk(t(a)))
            q = rd(f'tokyo/r{y}-{rep}-{u}')
            it = [t(b) for b in re.findall(r'(?s)<li><a href="#\d+">(.*?)</a></li>', q)]
            it = it or [t(b) for b in re.findall(r'(?s)<h4 id="[^"]*">(.*?)</h4>', q)]
            if not g or not it:
                bad.append((y, rep, u, t(a), len(it), kind))
                continue
            qs.append(dict(date=d, kind=kind, name=nm(g[1]), group=g[2], items=it, url=f'{T}/netreport/{y}/{rep}/{u}.html'))
    return dict(members=ms, seats=seats, questions=qs, bad=bad)


def kanagawa():
    KI, ms, seats, grp = 'kanagawa/', [], {}, {}
    s = rd(KI + 'group')
    tab = s[:s.index('id="jimin"')]
    want = {nk(t(a)): int(nk(t(d)).rstrip('人')) for a, _, _, d in re.findall(r'(?s)<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*</tr>', tab)}
    for h, b in re.findall(r'(?s)<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|<div id="tmp_inq)', s[s.index('id="jimin"') - 200:]):
        g = nk(t(h, ''))
        for i in re.findall(r'/gikai/(p\d+)\.html', b):
            grp[i] = g
    kana = {}
    for i, a, k in re.findall(r'(?s)/gikai/(p\d+)\.html"[^>]*>(.*?)</a>.*?</td>\s*<td[^>]*>(.*?)</td>', rd(KI + 'name')):
        kana[i] = nm(k)
    s = rd(KI + 'zone')
    for h, b in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|<div id="tmp_inq)', s):
        m = re.match(r'(.+?)\s*定数(\d+)人', nk(t(h)))
        if not m:
            continue
        seats[m[1]] = int(m[2])
        for i, a in re.findall(r'(?s)/gikai/(p\d+)\.html"[^>]*>(.*?)</a>', b):
            if nm(a):
                f = {nk(t(k)).rstrip(':'): v for k, v in re.findall(r'(?s)<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>', rd(KI + 'm-' + i))}
                ps = [x for x in (nk(t(y)) for y in re.split(r'(?i)<br\s*/?>|</p>', f.get('委員会', ''))) if x]
                ps = [nk(t(v)) for k, v in re.findall(r'(?s)<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>', rd(KI + 'm-' + i)) if not t(k) and re.search('議長|監査', v)] + ps
                ms.append(dict(id=i, name=nm(a), kana=nm(f.get('よみがな', '')) or kana.get(i, ''), group=grp.get(i, ''), district=m[1], terms=None, posts=ps, url=f'{K}/gikai/{i}.html'))
    qs, bad = [], []
    for p in sorted(glob.glob(W + 'kanagawa/r0*.html')):
        f = os.path.basename(p)[:-5]
        s, y = rd(KI + f), 2018 + int(f[1:3])
        s = s[s.index('<h1'):]
        d = kind = who = None
        for tag, b in re.findall(r'(?s)<(h3|h4|table)\b[^>]*>(.*?)</\1>', s):
            x = nk(t(b, '' if tag != 'table' else ' '))
            m = re.search(r'(\d+)月(\d+)日.*?(代表質問|一般質問)', x)
            if tag != 'table' and m:
                d, kind, who = f'{y}-{int(m[1]):02d}-{int(m[2]):02d}', m[3], None
            elif tag != 'table' and '議員' in x and d:
                m = re.match(r'(.+?)\s*議員\s*[(](.+?)[)]', x)
                if not m:
                    bad.append((f, x))
                    continue
                who = (nm(m[1]), m[2])
            elif tag == 'table' and who:
                it = []
                for tr in re.findall(r'(?s)<tr\b[^>]*>(.*?)</tr>', b):
                    c = re.findall(r'(?s)<t[dh]\b[^>]*>(.*?)</t[dh]>', tr)
                    ls = [nk(t(z)) for z in re.split(r'(?i)<br\s*/?>|</p>|</div>|</li>', c[0])] if c else []
                    sub = []
                    for z in ls:
                        if not z or '質問の要旨' in z:
                            continue
                        if re.match(r'\d{1,2}(?:\s+\S|[^\d\s(年月日.])', z) or not (it or sub):
                            it.append(re.sub(r'^\d+\s*', '', z))
                            sub = [z]
                        elif re.match(r'[(]\d+[)]', z):
                            it[-1] += ' ' + re.sub(r'^[(](\d+)[)]\s*', r'\1．', z)
                        elif re.match(r'[アイウエオカキク]\s', z):
                            continue
                        else:
                            it[-1] += z
                it = [re.sub(r'\s*[(](\d+)[)]\s*', r' \1．', x) if ' ' in x and re.search(r'\s[(]1[)]\s', x) else x for x in it]
                qs.append(dict(date=d, kind=kind, name=who[0], group=who[1], items=it, url=f'{K}/gikai/{f}.html'))
                who = None
            elif who is None and tag == 'table' and d:
                bad.append((f, d, x[:60]))
    return dict(members=ms, seats=seats, questions=qs, bad=bad, want=want)


def outline(ls):
    """「質問予定概要」の項目の列 → ['題名 1．小見出し 2．小見出し', ...]。題名の途中の改行をつなぐ。"""
    it, n, sub = [], 0, False
    for x in ls:
        x = re.sub(r'\s+', ' ', x).strip()
        c = re.match(r'<(\d+)>\s*', x)
        if c and it:  # ①②: 小見出し。(1)(2)の下にあるときは「・」でつなぐ
            it[-1] += (f' {c[1]}．' if not re.search(r'\d．', it[-1]) or re.search(rf' {int(c[1]) - 1}．(?!.*\d．)', it[-1]) and not sub else '' if it[-1][-1] == '．' else '・') + x[c.end():]
            continue
        m = re.match(r'(\d{1,2})\s*(?:[.,、:)]\s*|\s+|(?=[^\d\s年月日.,%億万人名周回度次期号]))(?=\S|$)', x)
        if m and int(m[1]) == n + 1:
            n, sub = n + 1, False
            it.append(x[m.end():])
        elif re.match(r'[(]\d+[)]', x) and it:
            sub = True
            it[-1] += ' ' + re.sub(r'^[(](\d+)[)]\s*', r'\1．', x)
        elif it:
            it[-1] += ('' if not re.search(r'[A-Za-z]$', it[-1]) or not re.match(r'[A-Za-z]', x) or re.search(r'[A-Z]$', it[-1]) and re.match(r'[A-Z]+(?![a-z])', x) else ' ') + x
        else:
            it.append(x)
    return [re.sub(r'(?<=[^\x00-\x7f])\s(?=[^\x00-\x7f\s])', '', x).strip(' ・') for x in it]


def osaka():
    s = rd('osaka/group')
    full, want = {}, {}
    for a, b, _, n in re.findall(r'(?s)<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*</tr>', s):
        if re.fullmatch(r'\d+', nk(t(n))):
            full[t(b)], want[t(a)] = t(a), int(nk(t(n)))
    kana = {}
    for i, k in re.findall(r'(?s)/sugatami20/(\w+)\.html"[^>]*>(.*?)</a>', rd('osaka/name')):
        if nm(k):
            kana[i] = nm(k)
    s, ms, seats, city, dist = rd('osaka/zone'), [], {}, '', None
    for tr in re.findall(r'(?s)<tr>(.*?)</tr>', s[s.index('<h1'):]):
        c = re.findall(r'(?s)<td[^>]*>(.*?)</td>', tr)
        i = next((j for j, x in enumerate(c) if '/sugatami20/' in x), None)
        if i is None:
            continue
        if i >= 2:
            raw = html.unescape(re.sub(r'<[^>]+>', '', c[0])).strip('\r\n\t ')
            d = nk(t(c[0]))
            m = re.match(r'(大阪市|堺市)(.+)', d)
            if m:
                city = m[1]
            elif not d.endswith('区'):
                city = ''
            dist = d if m or not city else city + d
            seats[dist] = int(nk(t(c[1])))
        pid, a = re.search(r'(?s)/sugatami20/(\w+)\.html"[^>]*>(.*?)</a>', c[i]).groups()
        f = {t(k): v for k, v in re.findall(r'(?s)<t[hd][^>]*>((?:(?!</t[hd]>).)*?)</t[hd]>\s*<td[^>]*>(.*?)</td>', rd('osaka/m-' + pid))}
        n = re.search(r'(\d+)回', nk(t(f.get('当選回数', ''))))
        ps = [x for x in (nk(t(y)) for y in re.split(r'(?i)<br\s*/?>|</p>|、', next((v for k, v in f.items() if k.startswith('所属')), ''))) if x]
        ms.append(dict(id=pid, name=nm(a), kana=kana.get(pid, ''), group=full[t(c[i + 1])], district=dist, terms=int(n[1]) if n else None, posts=ps, url=f'{O}/o170010/gikai_somu/sugatami20/{pid}.html'))
    # 府議会だより: 質問の項目(代表質問)と、いちばん初めの質問の要旨(一般質問)
    note = {}
    for p in sorted(glob.glob(W + 'osaka/dayori*.html')):
        n = re.search(r'dayori(\d+)', p)[1]
        s = rd('osaka/dayori' + n)
        s = s[s.index('<h1'):]
        yr = era(re.search(r'令和\S+?年(?:（\d+年）)?\d+月\d+日', t(s, ''))[0])
        pub = re.search(r'年(?:\(\d+年\))?(\d+)月', nk(t(s, '')))
        who, day, ses = [], None, None
        for tag, b in re.findall(r'(?s)<(h[2-6]|p|li)\b[^>]*>(.*?)</\1>', s):
            x = nk(t(b, ''))
            m = re.search(r'(\d+)月(\d+)日\(代表質問\)', x)
            if tag[0] == 'h' and m:
                y = yr if int(m[1]) <= int(pub[1]) else yr - 1
                day, who = f'{y}-{int(m[1]):02d}-{int(m[2]):02d}', []
                continue
            if tag == 'h2':
                day = None
                m = re.search(r'令和(\d+)年(\d+)月定例会一般質問の主な項目', x)
                ses = (2018 + int(m[1]), int(m[2])) if m else None
            if tag[0] == 'h' and re.search('議決|議案の|可決', x):
                day = None
            if day:
                w = re.search(r'^(.+?)\s*\[', x) if tag == 'p' else None
                if w and len(w[1]) < 20:
                    who.append(norm(w[1]))
                    note[(who[-1], day)] = []
                elif who and (tag == 'li' or (tag in ('h3', 'h4') and '他の主な' not in x and '議員団' not in x)):
                    for q in who:
                        note[(q, day)].append(x)
            elif tag == 'p' and '[' in x and ses:
                z = re.split(r'(?i)<br\s*/?>', b)
                j = next((j for j, y in enumerate(z) if re.search(r'\[.+\]', nk(t(y, '')))), None)
                g = re.match(r'(?:(無所属|\S{2})\s+)?(.+?)\s*\[', nk(t(z[j], ''))) if j is not None else None
                if g and len(z) > j + 1:
                    note.setdefault((norm(g[2]), ses), []).append(nk(t(z[j + 1], '')))
    qs, bad = [], []
    # どの号に載るか: 質問の月 → 号。9月→12月号、11・12月→1月号、2・3月→4月号、6月→次の9月号または7月号
    for p in sorted(glob.glob(W + 'osaka/q-*.html')):
        s = rd('osaka/' + os.path.basename(p)[:-5])
        s = s[s.index('<h1'):s.index('tmp_other_info')]
        y, mon = re.match(r'令和(\d+)年(\d+)月', nk(t(s))).groups()
        y = 2018 + int(y)
        kind = d = None
        for tag, b in re.findall(r'(?s)<(h[1-6]|li|p)\b[^>]*>(.*?)</\1>', s):
            x = nk(t(b, ''))
            if tag[0] == 'h' and tag != 'h1' or tag == 'p':
                m = re.search(r'(\d+)月(\d+)日', x)
                kind = x if x in ('一般質問', '代表質問') else kind
                d = f'{y}-{int(m[1]):02d}-{int(m[2]):02d}' if m else d
            elif tag == 'li':
                m = re.match(r'(.+?)\s*(?:議員)?\s*[(]+(.+?)[)]+$', x)
                if not m or not d or not kind:
                    bad.append((p[-20:], x))
                    continue
                qs.append(dict(date=d, kind=kind, name=nm(m[1]), group=m[2], items=[], url=O + URLS[os.path.basename(p)[2:-5]], ses=(y, int(mon))))
    pdf = {}
    raw = json.load(open(W + 'osaka/pdf.json', encoding='utf-8'))
    for m in ms:
        s = rd('osaka/m-' + m['id'])
        s = s[s.find('任期中の'):] if '任期中の' in s else ''
        for u in re.findall(r'href="(/documents/\d+/[^"/]+\.pdf)"', s):
            x = raw['p' + u[10:-4].replace('/', '-')]
            if norm(x['who'] or '') != norm(m['name']):
                print('  氏名の読み取りちがい', m['name'], x['who'], u)
            pdf[('一般質問', norm(m['name']), x['date'])] = (outline(x['lines']), O + u)
    names = {norm(m['name']): m for m in ms}
    first = min(q['date'] for q in qs)
    have = {(norm(q['name']), q['date']) for q in qs}
    for k in [k for k in pdf if k[1:] not in have and k[2] >= first]:
        c = [d for n, d in have if n == k[1] and d[:7] == k[2][:7]]
        if len(c) == 1:
            pdf[(k[0], k[1], c[0])] = pdf.pop(k)
    used = set()
    for q in qs:
        k = (norm(q['name']), q.pop('ses') if q['kind'] == '一般質問' else q.pop('ses') and q['date'])
        used.add(k)
        q['items'] = note.get(k, [])
        if q['kind'] == '代表質問' and sum(x['date'] == q['date'] and x['group'] == q['group'] and x['kind'] == q['kind'] for x in qs) == 2 and q['items']:
            q['pair'] = True  # 会派の2人で行った質問。どちらが何を聞いたかは分けて載っていない
        if (q['kind'], norm(q['name']), q['date']) in pdf:
            q['items'], q['url'] = pdf.pop((q['kind'], norm(q['name']), q['date']))
        elif q['kind'] == '一般質問' and q['items']:
            q['part'] = True  # 府議会だよりに載った、主な質問1つだけ
    # 2024年3月までの一覧は公式ページにない。議員のページにある「質問予定概要」だけで足す(いまの議員の分)
    ab = {v: k for k, v in full.items()}
    for (kind, n, d), (it, u) in list(pdf.items()):
        if d < first:
            qs.append(dict(date=d, kind=kind, name=names[n]['name'], group=ab[names[n]['group']], items=it, url=u))
            del pdf[(kind, n, d)]
    print('  概要の日付が一覧と合わない', [(n, d) for _, n, d in pdf])
    return dict(members=ms, seats=seats, questions=qs, bad=bad, want=want, left=[k for k in note if k not in used])


ALIAS = {}
URLS = {}
for n in ('y8', 'y7', 'y6'):
    for u in re.findall(r'href="(/o170020/[^"]+)\.html"', rd('osaka/' + n)):
        URLS[u.split('/')[-1]] = u + '.html'

if __name__ == '__main__':
    import collections
    os.makedirs(R + '/data/giin', exist_ok=True)
    for f in (tokyo, kanagawa, osaka):
        r = f()
        ms, qs = r['members'], link(r['members'], r['questions'], ALIAS)
        cnt, cd = (collections.Counter(m[k] for m in ms) for k in ('group', 'district'))
        print('=====', f.__name__, len(ms), '人 / 定数', sum(r['seats'].values()), '選挙区', len(r['seats']), '質問', len(qs), qs[-1]['date'], '〜', qs[0]['date'])
        print('欠員', {d: (n, cd[d]) for d, n in r['seats'].items() if n != cd[d]})
        print('いまは議員でない', dict(collections.Counter(q['name'] for q in qs if not q['member'])))
        print('項目なし', [(q['date'], q['kind'], q['name']) for q in qs if not q['items']], 'よみなし', [m['name'] for m in ms if not m['kana']])
        print('委員会なし', [m['name'] for m in ms if not m['posts']], '残り', r.get('left'), '長い', max(len(x) for q in qs for x in q['items']))
        assert not r['bad'], r['bad'][:9]
        assert 'want' not in r or r['want'] == dict(cnt), (r['want'], cnt)
        assert all(cd[d] <= n for d, n in r['seats'].items()) and set(cd) <= set(r['seats']), cd
        assert len({m['id'] for m in ms}) == len(ms) and all(m['group'] and m['name'] for m in ms)
        assert not re.search(r'〒|\d{2,4}-\d{2,4}-\d{4}|住所|電話', json.dumps(ms, ensure_ascii=False)), '連絡先がまざった'
        with open(f'{R}/data/giin/{f.__name__}.json', 'w', encoding='utf-8', newline='\n') as g:
            json.dump(dict(seats=r['seats'], members=ms, questions=qs), g, ensure_ascii=False, indent=1)
            g.write('\n')
