"""徳島県議会の公式ページから data/giin/tokushima.json を作る。使い方: python -X utf8 scripts/pref/tokushima.py"""
import re, sys, urllib.parse
from common import get, key, links, rows, save, text

S = 'tokushima'
T = 'https://www.pref.tokushima.lg.jp/gikai/'
LIST = T + 'giin/senkyoku/'
ZONE = 'https://www.pref.tokushima.lg.jp/kenseijoho/senkyo/2012013100125/'  # 議員名簿の「（9人）」は今いる人数なので、定数はこちらから
z = lambda s: re.sub(r'[\u200b\ufeff]', '', s)


def members():
    b = re.sub(r'<(ul|li)\b[^>]*>', r'<\1>', z(get(S, LIST)[0]))
    seats, ms = {}, []
    for r in rows(get(S, ZONE)[0]):
        c = [text(x) for x in r]
        n = [x for x in c if re.fullmatch(r'\d+人?', x)]
        if n and c[0].endswith('選挙区'):
            seats[re.sub(r' ?選挙区$', '', c[0])] = int(n[-1].rstrip('人'))
    now = {}
    for h, body in re.findall(r'(?s)<h3\b[^>]*>(.*?)</h3>(.*?)(?=<h3|<h2|$)', b):
        m = re.match(r'(.+?) ?選挙区\((\d+)人\)', text(h))
        if not m:
            continue
        d = m[1]
        now[d] = int(m[2])
        for u, a, g, n in re.findall(r'(?s)<a href="\s*([^"]+/gikai/giin/\w+/)"[^>]*>(.*?)</a>\s*<ul>\s*<li>所属会派：(.*?)</li>\s*<li>当選回数：(.*?)</li>', body):
            name, kana = re.match(r'(.+?)\s*\((.+?)\)', text(a)).groups()
            p = re.sub(r'<(ul|li)\b[^>]*>', r'<\1>', z(get(S, u)[0]))
            i = p.find('委員会など')
            i = max(i, p.find('委員会等')) if i < 0 else i
            m = re.search(r'(?s)<ul>(.*?)</ul>', p[i:]) if i > 0 else None
            posts = [text(x) for x in re.findall(r'(?s)<li>(.*?)</li>', m[1])] if m else []
            if not posts:
                print('委員会なし', name)
            ms.append(dict(id=u.rstrip('/').rsplit('/', 1)[1], name=name, kana=kana, group=text(g), district=d,
                           terms=int(re.search(r'\d+', text(n))[0]), posts=posts, url=u))
    for d in now:
        assert now[d] == sum(m['district'] == d for m in ms), (d, now[d])
    return seats, ms


def questions(ms):
    ix = {key(m['name']): m['id'] for m in ms}
    pages = {}
    for t in ('', 'r07/', 'r06/', 'r05/'):
        b, u = get(S, T + 'honkaigi/gaiyou/' + t)
        for h, x in links(b, u):
            if '質問項目' in x and '7213580' not in h:  # 令和5年2月(改選の前)は入れない
                pages[h.strip().replace('/gaiyou/%20', '')] = 1
    kind, qs = kinds(), []
    for u in pages:
        b = re.sub(r'<(ul|ol|li)\b[^>]*>', r'<\1>', z(get(S, u)[0]))
        b = b[b.rfind('<h1'):]
        title = text(b[:b.find('</h1>')])
        y = re.search(r'令和(\d+)年', title)
        d, n0 = None, len(qs)
        want = len(re.findall(r'<a href="#(?:daihyou|ippan)[^"]*"[^>]*>\s*[^<\s]', b))
        for h, rest in re.findall(r'(?s)<h[2-4]\b[^>]*>(.*?)</h[2-4]>(.*?)(?=<h[2-4]\b|$)', b):
            x = text(h)
            m = re.search(r'令和(\d+)年 ?(\d+)月 ?(\d+)日.*?((?:代表|一般).*質問)', x)
            if m:
                d, day = f'{2018 + int(m[1])}-{int(m[2]):02d}-{int(m[3]):02d}', m[4]
                continue
            m = re.match(r'(.+?) ?\((.+)\)$', x)
            o = re.search(r'(?s)<ol>(.*)</ol>', rest)
            if not m or not d:
                if x and '定例会' not in x and '問い合わせ' not in x and '-v' in sys.argv:
                    print('見出し?', u, x)
                continue
            k = kind.get((d, key(m[1]))) or (day if '・' not in day else None)
            if not k or day not in (k, '代表・一般質問'):
                print('代表か一般かが合わない', d, m[1], k, day)
            items = top(o[1]) if o else []
            if not items:
                print('題名がない', u, x, text(rest)[:80])
                continue
            qs.append(dict(date=d, kind=k, name=m[1], group=m[2], items=items, url=u, member=ix.get(key(m[1]), '')))
        if '-v' in sys.argv:
            print(title, u, len(qs) - n0, '目次', want, sorted({(q['date'], q['kind']) for q in qs[n0:]}))
    return qs


def kinds():
    """{(日付, 名前): 代表質問か一般質問}。質問項目のページは「代表・一般質問」の日にどちらかを書いていないので、録画配信の一覧で見分ける。"""
    out = {}
    b, u = get(S, T + 'honkaigi/haishin/ichiran/')
    for h, t in links(b[b.rfind('<h1'):], u):
        m = re.match(r'令和(\d+)年\d+月定例会', t)
        if not m or int(m[1]) < 5:
            continue
        c = get(S, h)[0]
        x = text(c[c.rfind('<h1'):])
        for mo, dy, body in re.findall(r'(\d+)月 ?(\d+)日 ?\(.\)(.*?)(?=\d+月 ?\d+日|$)', x):
            for k, n in re.findall(r'(代表質問|一般質問) ?\d+ ?(.+?)(?= ?(?:代表質問|一般質問|議会一覧|お問い合わせ|$))', body):
                out[f'{2018 + int(m[1])}-{int(mo):02d}-{int(dy):02d}', key(n)] = k
    return out


def top(o):
    """入れ子の一覧(小さい項目)を落として、大きい項目だけ。"""
    while True:
        n = re.sub(r'(?s)<(ul|ol)>(?:(?!<(?:ul|ol)>).)*?</\1>', '', o)
        if n == o:
            break
        o = n
    return [x for x in (text(y) for y in re.findall(r'(?s)<li>(.*?)</li>', o)) if x]


if __name__ == '__main__':
    seats, ms = members()
    qs = questions(ms)
    save(S, seats, ms, qs, dict(list=LIST, zone=LIST, asof='2026-12-28', unit='回', ex='鳴門', span='2023年6月から2026年12月まで',
         how='県議会のホームページにある、定例会ごとの「代表・一般質問項目」のページから集めました。代表質問と一般質問の区別は「録画配信」の一覧で確かめました。',
         limit=''))
