"""山口県議会の公式ページから data/giin/yamaguchi.json を作る。使い方: python -X utf8 scripts/pref/yamaguchi.py"""
import re, sys, urllib.parse
from common import get, key, links, rows, save, text

S = 'yamaguchi'
Y = 'https://www.pref.yamaguchi.lg.jp/site/gikai/'
LIST, ZONE = Y + '25262.html', Y + '25268.html'
z = lambda s: re.sub(r'[\u200b\ufeff]', '', s)


def members():
    seats = {}
    for r in rows(get(S, ZONE)[0]):
        c = [text(x) for x in r]
        for d, n in zip(c[::2], c[1::2]):
            if re.fullmatch(r'\d+人', n) and not d.startswith('計'):
                seats[d] = int(n[:-1])
    ms, d = [], ''
    b = z(get(S, LIST)[0])
    top = {key(n): t for t, n in re.findall(r'(副議長|議長) (\S+ \S+)', text(b[b.rfind('<h1'):].replace('議　長', '議長'))[:300])}
    chair = {}
    for r in rows(get(S, Y + '25263.html')[0]):
        c = re.match(r'(.+?) ?\(\d+人\)', text(r[0])) if len(r) > 2 else None
        for t, u in re.findall(r'(?s)(副委員長|委員長).*?/gikai/(\d+)\.html', r[1] if c else ''):
            chair[u, c[1] + '委員会'] = t
    for u, a in re.findall(r'<a href="/site/gikai/(\d+)\.html"[^>]*>(.*?)</a>', b[b.rfind('<h1'):]):
        if text(a) in seats:
            d = text(a)
            continue
        if not d or not text(a) or 'トップ' in text(a):
            continue
        p = z(get(S, Y + u + '.html')[0])
        rs = rows(p)
        f = {text(r[0]).replace(' ', ''): r[1] for r in rs if len(r) == 2}
        who = next(text(r[0]) for r in rs if len(r) == 1 and re.match(r'[ぁ-ん]', text(r[0])))
        kana = re.match(r'[ぁ-ん ]+', who)[0].strip()
        name = who[len(kana):].strip()
        assert key(name) == key(text(a)) and text(f['選挙区']) == d, (who, text(a), d, text(f['選挙区']))
        posts = [x + (f'({chair[u, x]})' if (u, x) in chair else '') for x in re.split(r'[、,]\s*|(?<=会) ', text(f['所属委員会等'])) if x]
        t = [top[k] for k in [key(name)] if k in top]
        ms.append(dict(id=u, name=name, kana=re.sub(r'(?<=\b\w) (?=\w\b)', '', kana), group=text(f['会派']), district=d,
                       terms=int(re.search(r'\d+', text(f['当選回数']))[0]), posts=[x for x in t if x not in posts] + posts, url=Y + u + '.html'))
    assert sum('委員長)' in x for m in ms for x in m['posts']) == len(chair), chair
    assert sorted(top.values()) == ['副議長', '議長'], top
    return seats, ms


def questions(ms):
    ix = {key(m['name']): m['id'] for m in ms}
    qs = []
    b, u = get(S, Y + '25214.html')
    b = b[b.rfind('<h1'):]
    for yy, body in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|$)', b):
        m = re.match(r'令和(\d+)年', text(yy))
        if not m or int(m[1]) < 5:
            continue
        y = 2018 + int(m[1])
        for h, t in links(body, u):
            k = re.match(r'(\d+)月(定例会|臨時会)', t)
            if not k or (y == 2023 and int(k[1]) < 5):
                continue
            c, cu = get(S, h)
            found = 0
            for h2, t2 in dict.fromkeys(links(c[c.rfind('<h1'):], cu)):
                if t2 in ('代表質問', '一般質問'):
                    n = page(h2, t2, y, ix, qs)
                    found += 1
                    if '-v' in sys.argv:
                        print(y, t, t2, n, h2)
            if not found:
                print('質問のページがない', y, t, h)
    return qs


def page(u, kind, y, ix, qs):
    s = z(get(S, u)[0])
    s = s[s.rfind('<h1'):]
    d, n = None, 0
    for tag in re.findall(r'(?is)<tr\b[^>]*>.*?</tr>|\d+月\d+日', re.sub(r'(?s)<!--.*?-->', '', s)):
        cells = [x for x in re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>', tag)]
        if not cells:
            m = re.fullmatch(r'(\d+)月(\d+)日', text(tag))
            if m:
                d = f'{y}-{int(m[1]):02d}-{int(m[2]):02d}'
            continue
        who = None
        for c in cells:
            x = text(c)
            m = re.match(r'(?:令和\d+年)?(\d+)月(\d+)日', x)
            if m:
                d = f'{y}-{int(m[1]):02d}-{int(m[2]):02d}'
                continue
            m = re.match(r'([^()\d]{2,12}?)\s*\(([^()]+)\)(?:\s*\d+分)?$', x)
            if m and not who:
                who = (m[1].strip(), m[2].strip())
                continue
            if who and re.match(r'1[ .、]*\D', x) and not re.match(r'\d+分', x):
                lines = [text(v) for v in re.split(r'(?i)<br\s*/?>|</p>|</div>|</li>', c)]
                items, last = [], ''
                for v in lines:
                    k = re.match(r'(\d+)[ .、]*(\D.*)', v)
                    if k and int(k[1]) == len(items) + 1:
                        items.append(k[2].strip())
                        last = 'top'
                    elif not v:
                        continue
                    elif re.match(r'[(①-⑳ア-ン・]', v):
                        last = 'sub'
                    elif last == 'top' and '-v' in sys.argv:
                        print('つづき?', u, who, v)
                    elif '-v' in sys.argv:
                        print('?', u, who, v)
                items = [i for i in items if i != 'その他']
                assert d, (u, who)
                qs.append(dict(date=d, kind=kind, name=who[0], group=who[1].replace(' ', ''), items=items, url=u, member=ix.get(key(who[0]), '')))
                n += 1
                who = None
        if who and '-v' in sys.argv:
            print('題名が読めない', u, who, [text(c)[:60] for c in cells])
    return n


if __name__ == '__main__':
    seats, ms = members()
    qs = questions(ms)
    save(S, seats, ms, qs, dict(list=LIST, zone=LIST, asof='2026-12-28', unit='回', ex='山口市', span='2023年6月から2026年12月まで',
         how='県議会のホームページにある、定例会ごとの「代表質問通告者一覧表」と「一般質問通告者一覧表」から集めました。大きい項目の題名だけを、公式の言葉のままのせています。',
         limit='「その他」とだけ書かれた項目は入れていません。'))
