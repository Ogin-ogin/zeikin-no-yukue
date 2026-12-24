"""国会の公式ページを data/raw/kokkai へ取っておく。途中で止まっても続きから。
python -X utf8 scripts/fetch_kokkai.py [秒数]   名簿も取り直すときは data/raw/kokkai を空にする"""
import json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = R + '/data/raw/kokkai'
S = 'https://www.shugiin.go.jp/internet/'
G = S + 'itdb_gian.nsf/html/gian/'
A = 'https://www.sangiin.go.jp/japanese/'
KAI = (221, 222)
END = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 90)


def dec(b):
    return b.decode('cp932' if b'shift_jis' in b[:3000].lower() else 'utf-8', 'replace')


def get(name, url):
    p = f'{RAW}/{name}'
    if not os.path.exists(p):
        if time.time() > END:
            return None
        b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'zeikin-no-yukue/0.1'}), timeout=25).read()
        with open(p, 'wb') as f:
            f.write(b)
        time.sleep(.2)
    return dec(open(p, 'rb').read())


def many(jobs):
    def one(j):
        try:
            return get(*j)
        except Exception as x:
            print('NG', j[0], x)
    with ThreadPoolExecutor(3) as ex:
        r = list(ex.map(one, jobs))
    print(jobs[0][0], len(jobs), '残り', sum(x is None for x in r), flush=True)
    return r


def roster():
    """衆議院・参議院の名簿。本名の欄(通称を使う議員)は取りこまない。"""
    clean = lambda s: re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', s)).strip()
    o = []
    for i in range(1, 11):
        s = get(f'shu{i}.html', S + f'itdb_annai.nsf/html/statics/syu/{i}giin.htm')
        for pid, nm, kana, g, d, t in re.findall(r"(?s)profile/(\w+)\.html.>(.*?)</a>.*?<TT[^>]*>(.*?)</TT>.*?<CENTER>(.*?)</CENTER>.*?<TT[^>]*>(.*?)</TT>.*?<CENTER>(.*?)</CENTER>", s):
            o.append(dict(house='衆議院', pid=pid, name=re.sub('君$', '', clean(nm)), kana=clean(kana), group=clean(g), zone=clean(d), terms=clean(t), url=S + f'itdb_giinprof.nsf/html/profile/{pid}.html'))
    s = get('san.html', A + 'joho1/kousei/giin/222/giin.htm')
    for pid, nm, kana, g, d, t in re.findall(r'(?s)<td><a href="\.\./profile/(\d+)\.htm"[^>]*>(.*?)</a>.*?</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>', s):
        o.append(dict(house='参議院', pid=pid, name=clean(re.split('<BR>', nm, flags=re.I)[0]), kana=clean(kana), group=clean(g), zone=clean(d), until=clean(t), url=A + f'joho1/kousei/giin/profile/{pid}.htm'))
    return o


def lists():
    v, k = [], []
    for n in KAI:
        s = get(f'v{n}.html', A + f'touhyoulist/{n}/vote_ind.htm')
        v += [(f'vote-{x}.html', A + f'touhyoulist/{n}/{x}.htm') for x in dict.fromkeys(re.findall(r'HREF="(\d+-\d+-v\d+)\.htm"', s))]
        s = get(f'k{n}.html', G + f'kaiji{n}.htm')
        k += [(f'keika-{x}.html', G + f'keika/{x}.htm') for x in re.findall(r'keika/(\w+)\.htm', s)]
    return v, list(dict.fromkeys(k))


def said(m):
    q = urllib.parse.urlencode(dict(speaker=m['name'].replace(' ', ''), nameOfHouse=m['house'], maximumRecords=1, recordPacking='json'))
    return (f"said-{m['house'][0]}{m['pid']}.json", 'https://kokkai.ndl.go.jp/api/speech?' + q)


if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True)
    ms = roster()
    print('名簿', len(ms), [sum(m['house'] == h for m in ms) for h in ('衆議院', '参議院')])
    v, k = lists()
    many(v), many(k), many([said(m) for m in ms])
