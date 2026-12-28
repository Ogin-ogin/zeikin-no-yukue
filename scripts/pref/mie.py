"""三重県議会 → data/giin/mie.json。使い方: python -X utf8 scripts/pref/mie.py"""
import re, sys
from common import get, key, links, rows, save, text
from daimoku import clean, items, lines

S, B = 'mie', 'https://www.pref.mie.lg.jp/KENGIKAI/'
LIST, ZONE, Q = B + '89263000001_00001.htm', B + '08096011310.htm', B + '08212011673_00001.htm'


def roster():
    seats, ms = {}, []
    for r in rows(get(S, ZONE)[0]):
        if len(r) == 3 and re.fullmatch(r'\d+人', text(r[2])):
            seats[text(r[0]).removesuffix('選挙区')] = int(text(r[2])[:-1])
    b, u = get(S, LIST)
    for r in rows(b):
        r = r[-5:]
        if len(r) < 5 or not text(r[4]).isdigit():
            continue
        v = links(r[0], u)[0][0].strip()
        i = v.split('#')[1].strip()
        name = clean(text(r[0]))
        p = get(S, v.split('#')[0])[0]
        t = next(x for x in re.findall(r'(?s)<table[^>]*class="table-c".*?</table>', p) if key(clean(text(x))).find('名' + key(name)) >= 0)
        c = [[text(z) for z in y] for y in rows(t) if len(y) >= 2]
        f = {y[0]: ''.join(y[1:]) for y in c if y[0]}
        assert key(clean(f['氏名'])) == key(name) and f['所属会派'] == text(r[2]), (name, f)
        j = next(n for n, x in enumerate(c) if x[0] == '所属委員会')
        ps = [c[j][1]]
        for a, z, *_ in c[j + 1:]:
            if a:
                break
            ps.append(z)
        ms.append(dict(id=re.sub(r'15$', '', i), name=name, kana=text(r[1]), group=text(r[2]), district=text(r[3]).replace(' ', ''), terms=int(text(r[4])), posts=[x for x in ps if x], url=v))
    return seats, ms


def questions(ms):
    who = {key(m['name']): m for m in ms}
    qs, log = [], []
    ls = [(re.match(r'令和(\d+)年(?:第\d回)?定例会 (\d+)月定例月会議 質問(項目|者)$', t), v) for v, t in links(*get(S, Q))]
    ses = {}
    for m, v in ls:
        if m and (int(m[1]), int(m[2])) >= (5, 6):
            ses.setdefault((2018 + int(m[1]), int(m[2])), {})[m[3]] = v
    for (y, mon), v in ses.items():
        day, kind, dates = None, None, {}
        for r in rows(get(S, v['者'])[0]):
            c = [clean(text(x)) for x in r]
            for x in c:
                if re.search('代表質問|一般質問', x) and len(x) < 12:
                    kind = re.search('代表質問|一般質問', x)[0]
                m = re.match(r'(\d+)月(\d+)日', x)
                if m:
                    day = f'{y + (int(m[1]) < 2 and mon > 10)}-{int(m[1]):02d}-{int(m[2]):02d}'
            c = [x for x in c if x and not re.search(r'質問$|月\d+日|\d[::]\d', x)]
            if day and len(c) >= 2 and c[0] not in ('氏 名', '月 日'):
                dates.setdefault(key(c[0]), []).append((day, kind, c[1]))
        p, _ = get(S, v['項目'])
        p = p[p.index('<h1'):p.index('ページID')]
        got = set()
        for h, c in re.findall(r'(?s)<strong>((?:(?!</?strong).)*?議員(?:(?!</?strong).)*?)</strong>(.*?)(?=<strong>(?:(?!</?strong).)*?議員|\Z)', p):
            g = re.match(r'(.+?)\s*議員\s*\((.+?)\)', clean(text(h)))
            n = key(g[1])
            if len(dates.get(n, [])) != 1:
                print('日付', y, mon, g[0], dates.get(n)); continue
            d, k, gr = dates[n][0]
            it = items([x for x in lines(c) if not re.match('ページのトップ', x)], log)
            if not it:
                print('題名なし', y, mon, g[0]); continue
            got.add(n)
            qs.append(dict(date=d, kind=k, name=who[n]['name'] if n in who else g[1], group=g[2], items=it, url=v['項目'], member=who[n]['id'] if n in who else ''))
        print(y, mon, len(got), '質問項目にない人', {n: dates[n] for n in dates if n not in got})
    return qs, log


if __name__ == '__main__':
    seats, ms = roster()
    qs, log = questions(ms) if 'roster' not in sys.argv else ([], [])
    if 'log' in sys.argv:
        for x in log: print(x)
        print('名簿にない', {q['name'] for q in qs if not q['member']})
    save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='期', ex='津市', span='2023年6月から2026年12月まで' if qs else '',
         how='三重県議会のホームページの「質問者・質問項目」から集めました。質問した日は、同じ所にある「質問者」のページで確かめました。', limit=''))
