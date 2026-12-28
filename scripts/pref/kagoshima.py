"""鹿児島県議会の公式ページから data/giin/kagoshima.json を作る。使い方: python -X utf8 scripts/pref/kagoshima.py"""
import html, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
S, G = 'kagoshima', 'https://www.pref.kagoshima.jp/aa02/gikai/'
V = 'https://kagoshima-pref.stream.jfit.co.jp/'
CIRC = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳'
LIST, ZONE = G + 'giin/profile/index.html', G + 'giin/senkyoku/index.html'


def pages(url, part):
    b, u = c.get(S, url)
    return list(dict.fromkeys((h, t) for h, t in c.links(b, u) if part in h and 'index' not in h))


def roster():
    group = {p: t for k, t in pages(G + 'giin/kaiha/index.html', '/giin/kaiha/') for p, _ in pages(k, '/giin/profile/')}  # 会派の正式な名前
    seats, ms = {}, []
    for a, t in pages(ZONE, '/giin/senkyoku/'):
        t = t.removesuffix('区')
        seats[t] = int(re.search(r'定数(\d+)人', c.text(c.get(S, a)[0]))[1])
        for p, _ in pages(a, '/giin/profile/'):
            b, _ = c.get(S, p)
            m = re.fullmatch(r'(\S+ \S+) ?\(([ぁ-ゖー]+ [ぁ-ゖー]+)\)', c.text(re.search(r'(?s)<h1>(.*?)</h1>', b)[1]))
            d = {c.text(x[0]): x[1] for x in c.rows(b) if len(x) == 2 and c.text(x[0]) in ('選挙区', '当選回数', '所属委員会')}
            assert c.text(d['選挙区']).removesuffix('区') == t, p
            posts = [c.text(x) for x in re.split(r'<br[^>]*>|</p>', d['所属委員会'])]
            ms.append(dict(id=p.split('/')[-1][:-5], name=m[1], kana=m[2], group=group[p], district=t, terms=int(c.text(d['当選回数'])[:-1]),
                           posts=[x for x in posts if x], url=p))
    return seats, ms


def titles(x):
    """「１ 大きい項目」と「① 小さい項目」。大きい項目が「農政関係について」のような分野の名前だけのときは、小さい項目をとる。"""
    out = []
    for y in re.split(r'<br[^>]*>', x):
        y = html.unescape(re.sub(r'<[^>]+>', '', y)).strip(' \r\n\t　')
        m = re.match(r'([0-9０-９]+|[①-⑳])[\s　．.]*(.+)', y)
        if m and m[1] in CIRC and out:
            out[-1][1].append(c.text(m[2]))
        elif m:
            out.append([c.text(m[2]), []])
    r = []
    for big, small in out:
        r += small if small and re.search(r'(関係|行政|姿勢|部)(について)?$', big) else [big]
    return [y for y in r if not re.fullmatch(r'その他(について)?', y) and len(y) <= 200]


def questions(ms):
    """鹿児島県議会中継(県議会のサイトからリンクされている公式の録画サイト)の、議員ごとの質問事項。"""
    ix, qs = {c.key(m['name']): m['id'] for m in ms}, []
    b, u = c.get(S, V + '?tpl=gikai_list&kaigi_id=1', fresh='--fresh' in sys.argv)
    for h, t in c.links(b, u):
        m = re.fullmatch(r'令和(\d+)年第(\d)回定例会', t)
        if not m or (int(m[1]), int(m[2])) < (5, 2):
            continue
        year = 2018 + int(m[1])
        b, _ = c.get(S, h)
        for url in dict.fromkeys(x for x, y in c.links(b, h) if re.search(r'(代表|一般)質問', y)):
            b, _ = c.get(S, url)
            d = re.search(r'(\d+)月(\d+)日\(.\).*?(代表質問|一般質問)', c.text(re.search(r'(?s)<h2[^>]*>(.*?)</h2>', b)[1]))
            for g, n, x in re.findall(r'(?s)result__item--name">(.*?)<br>(.*?)</span>.*?result__item--text">(.*?)</li>', b):
                name, items = re.sub(r' ?議員$', '', c.text(n)), titles(x)
                if items and name:
                    qs.append(dict(date=f'{year}-{int(d[1]):02}-{int(d[2]):02}', kind=d[3], name=name, group=c.text(g), items=items, url=url, member=ix.get(c.key(name), '')))
                elif name:
                    print('項目なし', url, name, c.text(x)[:60])
    return qs


def span(qs):
    a, b = min(q['date'] for q in qs), max(q['date'] for q in qs)
    return '{}年{}月から{}年{}月まで'.format(a[:4], int(a[5:7]), b[:4], int(b[5:7]))


if __name__ == '__main__':
    seats, ms = roster()
    qs = questions(ms)
    c.save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='鹿屋市・垂水市、奄美市', span=span(qs),
        how='県議会のサイトからリンクされている公式の録画サイト「鹿児島県議会中継」にのっている、議員ごとの質問事項を集めました。大きい題名が「農政関係について」のように分野の名前だけのときは、その下の小さい題名をのせています。',
        limit='200字をこえる長い文で書かれた項目は、のせていません。元のページで読めます。'))
