"""宮崎県議会の公式ページから data/giin/miyazaki.json を作る。使い方: python -X utf8 scripts/pref/miyazaki.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
S, G = 'miyazaki', 'https://www.pref.miyazaki.lg.jp/gikai/'
LIST, ZONE = G + 'about/members/50on/index.html', G + 'about/members/area/index.html'


def roster():
    seats, ms = {}, []
    b, u = c.get(S, ZONE)
    for a, t in dict.fromkeys((h, t) for h, t in c.links(b, u) if '/area/' in h and 'index' not in h):
        b, _ = c.get(S, a)
        b = b[b.find('<h1>'):b.find('id="tmp_lnavi"')]
        ps = list(dict.fromkeys(h for h, _ in c.links(b, a) if '/50on/' in h and 'index' not in h))
        dist = t.removesuffix('選挙区')
        seats[dist] = len(ps) + sum(int(x) for x in re.findall(r'欠員(\d+)名', c.text(b)))  # 定数 = いまの人数 + 欠員
        for p in ps:
            d = {c.text(x[0]): x[1] for x in c.rows(c.get(S, p)[0]) if len(x) == 2}
            v = {k: c.text(x) for k, x in d.items() if k in ('氏名', 'ふりがな', '会派', '選挙区', '当選回数')}
            assert v['選挙区'] == dist, p
            posts = [c.text(x) for x in re.split(r'<br[^>]*>|</p>', d['委員会'])]
            ms.append(dict(id=p.split('/')[-1][:-5], name=v['氏名'], kana=v['ふりがな'], group=v['会派'], district=dist,
                           terms=int(v['当選回数'][:-1]), posts=[x for x in posts if x], url=p))
    return seats, ms


def split(s):
    """「A、B、C等について」を1つずつに分ける。かっこの中の「、」では切らない。"""
    s = re.sub(r'\s*(等|など)?について[。 ]*$', '', s)
    out, n, cur = [], 0, ''
    for x in s:
        n += (x in '(「『') - (x in ')」』')
        if x == '、' and n == 0:
            out.append(cur)
            cur = ''
        else:
            cur += x
    return [y.strip() for y in out + [cur] if y.strip()]


def questions(ms):
    ix, qs = {c.key(m['name']): m['id'] for m in ms}, []
    b, u = c.get(S, G + 'session/teirei-rinji/index.html', fresh='--fresh' in sys.argv)
    for url in dict.fromkeys(h for h, t in c.links(b, u) if re.sub(r'\s', '', t) in ('代表質問', '一般質問')):
        b, _ = c.get(S, url)
        h1 = re.search(r'令和(\d+)年(\d+)月定例会(代表質問|一般質問)', re.sub(r'\s', '', c.text(re.search(r'(?s)<h1[^>]*>(.*?)</h1>', b)[1])))
        if not h1 or (int(h1[1]), int(h1[2])) < (5, 5):
            continue
        for x in re.split(r'<h2[^>]*>', b)[1:]:
            d = re.match(r'(\d+)月(\d+)日', re.sub(r'\s', '', c.text(x.split('</h2>')[0])))
            for r in c.rows(x) if d else []:
                if len(r) != 4 or not re.fullmatch(r'\d+', c.text(r[0])):
                    continue
                name = re.sub(r'\s*議\s*員$', '', c.text(re.sub(r'</?span[^>]*>', '', r[1].replace('<span', ' <span', 1))))
                mid = c.text(r[2]).split(' ')
                items = split(c.text(re.sub(r'</?span[^>]*>', '', r[3])))
                qs.append(dict(date=f'{2018 + int(h1[1])}-{int(d[1]):02}-{int(d[2]):02}', kind=h1[3], name=name, group=mid[-2] if len(mid) > 2 else '',
                               items=items, url=url, member=ix.get(c.key(name)) or ix.get(c.key(name).replace('斎', '斉'), '')))
    return qs


def span(qs):
    a, b = min(q['date'] for q in qs), max(q['date'] for q in qs)
    return '{}年{}月から{}年{}月まで'.format(a[:4], int(a[5:7]), b[:4], int(b[5:7]))


if __name__ == '__main__':
    seats, ms = roster()
    qs = questions(ms)
    c.save(S, seats, ms, qs, dict(asof='2026-12-28', span=span(qs), list=LIST, zone=ZONE, unit='回', ex='都城市、延岡市', how='県議会のサイトの「代表質問」「一般質問」の表の「主な質問内容」を集めました。もとの表は「〇〇、〇〇等について」と続けて書いてあるので、1つずつに分けています。', limit='もとの表は「主な」質問だけなので、このほかの質問もあります。'))
