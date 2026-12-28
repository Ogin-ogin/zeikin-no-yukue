"""新潟県議会。使い方: python -X utf8 scripts/pref/niigata.py"""
from kanto import *
S, H = 'niigata', 'https://www.pref.niigata.lg.jp/site/gikai/'
L, Z = H + '1356810287682.html', H + '1201798841125.html'


def committees():
    """議員 → 委員会。議員のページには書きまちがいがあるので、委員会別の名簿から読む。"""
    b, _ = get(S, H + '1356812477372.html')
    out = {}
    for cap, tb in re.findall(r'(?s)<caption[^>]*>(.*?)</caption>.*?<tbody>(.*?)</tbody>', b):
        for _, s in lines(tb):
            m = re.match(r'(.+?)\s*(?:\((副?委員長)\))?$', s)
            out.setdefault(key(m[1]), []).append(re.sub(r'\(.*', '', text(cap)) + (m[2] or ''))
    return out


def members():
    b, _ = get(S, Z)
    seats = {}
    left, right = [], []
    for c in rows(b):
        x = [text(y) for y in c]
        for i, y in enumerate(x):
            if y.endswith('選挙区') and i + 2 < len(x) and re.fullmatch(r'\d+人', x[i + 2]):
                (right if i else left).append((y[:-3], int(x[i + 2][:-1])))
    seats = dict(left + right)
    b, _ = get(S, L)
    ms, com = [], committees()
    for c in rows(b):
        a = links(c[0], L) if c else []
        if len(c) != 4 or not a:
            continue
        x = [text(y) for y in c]
        p, _ = get(S, a[0][0])
        h = re.match(r'(.+?)\s*\((.+?)\)\s*議員', text(re.search(r'(?s)<h1[^>]*>(.*?)</h1>', p)[1]))
        assert key(h[1]) == key(x[0]), (h[0], x[0])
        k = re.search(r'第\d+代(副?議長)', text(p))
        posts = ([k[1]] if k else []) + com.pop(key(x[0]), [])
        ms.append(dict(id=re.sub(r'\W', '', a[0][0].rsplit('/', 1)[1][:-5]), name=x[0], kana=h[2], group=x[2], district=x[1], terms=int(re.search(r'\d+', x[3])[0]), posts=posts, url=a[0][0]))
    assert not com, com
    return seats, ms


def questions():
    out = []
    for y in (5, 6, 7, 8):
        for mon in ('02', '06', '09', '12'):
            if (y, mon) == (5, '02'):
                continue
            u = f'{H}r0{y}{mon}-situmonnsitugisya.html'
            b, _ = get(S, u)
            d = kind = None
            for tag, a in re.findall(r'(?s)<(h[2-4]|caption|tr)\b[^>]*>(.*?)</\1>', b):
                if tag != 'tr':
                    m = re.match(r'(\d+)月(\d+)日\s*\(.*?\)\s*【?(代表質問|一般質問)?', text(a))
                    if m:
                        d, kind = f'{2018 + y}-{int(m[1]):02d}-{int(m[2]):02d}', m[3]
                    continue
                c = re.findall(r'(?s)<t[dh][^>]*>(.*?)</t[dh]>', a)
                if not kind or len(c) != 5 or text(c[0]) == '順序':
                    if kind and text(a) and len(c) != 5:
                        print('  ますの数がちがう', u, text(a)[:80])
                    continue
                it, left = outline(lines(c[3]))
                if left:
                    print('  残り', u, text(c[1]), left[:3])
                out.append(dict(date=d, kind=kind, name=text(c[1]), group=text(c[2]), items=it, url=u))
    return out


if __name__ == '__main__':
    seats, ms = members()
    qs = tie(ms, questions())
    save(S, seats, ms, qs, dict(list=L, zone=Z, asof='2026-12-28', unit='回', ex='佐渡市', span=span(qs),
         how='県議会のホームページの、定例会ごとの「質問・質疑者」から、代表質問と一般質問の題名を集めました。', limit='連合委員会での質疑は、入っていません。'))
