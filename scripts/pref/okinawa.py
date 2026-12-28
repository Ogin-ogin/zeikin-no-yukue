"""沖縄県議会の公式ページから data/giin/okinawa.json を作る。使い方: python -X utf8 scripts/pref/okinawa.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
S, W = 'okinawa', 'https://www.pref.okinawa.lg.jp'
G = W + '/kensei/gikai/'
LIST, ZONE, NOW = G + '1017039/1029763/index.html', G + '1017039/1029763/1029796.html', G + '1017039/1030394.html'
PDF = W + '/_res/projects/default_project/_page_/001/030/394/'
# 選挙区別のページ(2026年3月)のあとに議員になった2人。選挙区は、公式のチラシ(2026年10月6日現在・文字を取り出せないPDF)を見て写した。
NEW = {'高屋 優': 'うるま市', '座波 一': '島尻・南城市'}
IINKAI = [('総務企画', 13), ('経済労働', 12), ('文教厚生', 11), ('土木環境', 12), ('議会運営', 13), ('米軍基地関係特別', 13),
          ('沖縄振興・公共交通ネットワーク特別', 13), ('辺野古沖船舶転覆事故に関する調査特別', 13)]  # 表の上からの順と定数


def roster():
    b, u = c.get(S, ZONE)
    seats, ms = {}, []
    for t in re.findall(r'(?s)<table.*?</table>', b):
        cap = re.match(r'(\S+) \( (\d+) \)', c.text(re.search(r'(?s)<caption>(.*?)</caption>', t)[1]))
        seats[cap[1]] = int(cap[2])
        for r in c.rows(t)[1:]:
            m = re.match(r'(\S+ \S+?) ?\(([ぁ-ゖー]+ [ぁ-ゖー]+)\)', c.text(r[0]))
            assert m, r[0]
            url = c.links(r[0], u)[0][0]
            ms.append(dict(id=url.split('/')[-1][:-5], name=m[1], kana=m[2], group='', district=cap[1], terms=None, posts=[], url=url))
    for i, (n, d) in enumerate(NEW.items()):
        ms.append(dict(id=f'new2026-{i + 1}', name=n, kana='', group='', district=d, terms=None, posts=[], url=NOW))
    ms.sort(key=lambda m: list(seats).index(m['district']))
    ix = {c.key(m['name']): m for m in ms}
    pat = '|'.join(sorted(ix, key=len, reverse=True))
    # 会派と委員会は、もっと新しいPDF(2026年10月)から
    names = [m['name'] for m in ms]
    t = c.key(c.pdf_text(S, PDF + '261006_kaihabetu.pdf.pdf').split('議 員 一 覧')[-1])
    order = re.findall(pat, t)
    assert sorted(order) == sorted(ix), set(ix) ^ set(order)
    i = 0
    for g, n in (('沖縄自民党・無所属の会', 23), ('てぃーだ平和ネット', 7), ('立憲・無所属の会', 5), ('公明党', 4), ('日本共産党沖縄県議会議員団', 4),
                 ('沖縄社会大衆党', 3), ('無所属の会', 2)):
        for k in order[i:i + n]:
            ix[k]['group'] = g
        i += n
    t = c.key(c.pdf_text(S, PDF + '1014_iinkaibetu.pdf').split('副委員長', 1)[1])
    got = re.findall(rf'([◎○]?)({pat})', t)
    assert len(got) == sum(n for _, n in IINKAI), len(got)
    i = 0
    for g, n in IINKAI:
        assert len({k for _, k in got[i:i + n]}) == n, g
        for a, k in got[i:i + n]:
            ix[k]['posts'].append(g + '委員会' + {'◎': '(委員長)', '○': '(副委員長)', '': ''}[a])
        i += n
    return seats, ms


def questions(ms):
    ix, qs, seen = {c.key(m['name']): m['id'] for m in ms}, [], {}
    names = {c.key(m['name']): m['name'] for m in ms}
    pages, todo = {}, [G + '1016839/index.html']
    for y in (5, 6, 7, 8):  # 年のページ → 定例会のページ
        b, u = c.get(S, G + '1016839/index.html')
        yu = next(h for h, t in c.links(b, u) if t == f'議会情報 令和{y}年')
        b, u = c.get(S, yu, fresh='--fresh' in sys.argv and y == 8)
        for h, t in c.links(b, u):
            if re.match(rf'議会情報 令和{y}年 第\d回\(\d+月定例会\)', t) and '2月定例会' not in (t if y == 5 else ''):
                pages[h] = y
    for p, y in list(pages.items()):
        b, u = c.get(S, p)
        for h, t in c.links(b, u):
            if re.search(r'に関する情報', t) and '/1016839/' in h:
                b, u = c.get(S, h)
                break
        for h, t in c.links(b, u):
            if '.pdf' not in h or not re.search(r'\d+月\d+日\(.曜日\)\s*(代表質問|一般質問)', t):
                continue
            m = re.search(r'(\d+)月(\d+)日', t)
            date, kind = f'{2018 + y}-{int(m[1]):02}-{int(m[2]):02}', re.search(r'代表質問|一般質問', t)[0]
            q, on, prev = None, False, ''
            for ln in c.pdf_text(S, h).split('\n'):
                w = re.match(r'\d+ \d+分 ?(.+?)\((.+?)\)(?: |$)', ln) or (re.fullmatch(r'\d+分\s*', prev) and re.match(r'(.+?)\((.+?)\)\s*$', ln))
                prev = ln
                if w:
                    q = dict(date=date, kind=kind, name=names.get(c.key(w[1])) or re.sub(r'\s+', ' ', w[1]).strip(), group=w[2].strip(), items=[], url=h, member=ix.get(c.key(w[1]), ''))
                    on = False
                    k = (p, kind, c.key(q['name']))  # 1つの会で1人1回。【変更後】の表があれば、そちらをとる
                    if k not in seen or ('変更後' in t and '変更後' not in seen[k][0]):
                        if k in seen:
                            qs[:] = [z for z in qs if z is not seen[k][1]]
                        seen[k] = (t, q)
                        qs.append(q)
                    continue
                n = re.match(r' {0,3}(\d+) +(\S.*)', ln)
                if q and n and int(n[1]) == len(q['items']) + 1:
                    q['items'].append(n[2].strip())
                    on, wide = True, len(ln.strip())
                elif on and re.fullmatch(r'\s*(\d*|順位|順 位 時 間.*|答弁を求める者|※.*|[氏名会派()]|時間|質 +問 +要 +旨|(代表|一般)質問通告表|令和\d+年第.*定例会\)|\d+月\d+ ?日\(.\))\s*', ln):
                    continue  # ページの境目
                elif on:
                    last = q['items'][-1]
                    if wide < 38 and re.search(r'(について|[。)])$', last):  # 題名はここで終わり
                        on = False
                        continue
                    new = wide >= 34 and re.match(r' {4}\S', ln) and not re.match(r' *([(（][\dア-ン]+[)）]|[ア-ン] )', ln)
                    old = not ln.startswith(' ') and wide >= 34 and not re.match(r'[(（][\dア-ン]+[)）]|[ア-ン] |\d+ |※|(代表|一般)質問通告表|令和\d+年第', ln)
                    if (new or old) and ln.strip():
                        q['items'][-1] += ln.strip()
                        wide = len(ln.strip())
                    else:
                        on = False
    long = 0
    for q in qs:  # 200字をこえるものは題名ではなく長い文なので、のせない
        n = len(q['items'])
        q['items'] = [y for y in q['items'] if len(y) <= 200]
        long += n - len(q['items'])
    print('200字をこえてのせなかった項目', long)
    return [q for q in qs if q['items']]


def span(qs):
    a, b = min(q['date'] for q in qs), max(q['date'] for q in qs)
    return '{}年{}月から{}年{}月まで'.format(a[:4], int(a[5:7]), b[:4], int(b[5:7]))


if __name__ == '__main__':
    seats, ms = roster()
    qs = questions(ms)
    c.save(S, seats, ms, qs, dict(asof='2026-12-28', span=span(qs), list=LIST, zone=ZONE, unit='期', ex='名護市、沖縄市', how='県議会のサイトの「議会情報」にのっている、質問の通告表の PDF から、代表質問と一般質問の大きい項目の題名を集めました。', limit='200字をこえる長い文で書かれた項目は、のせていません。元の PDF で読めます。'))
