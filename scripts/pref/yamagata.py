"""山形県議会。使い方: python -X utf8 scripts/pref/yamagata.py"""
import re
import common as c
from kita import *

S, W = 'yamagata', 'https://www.pref.yamagata.jp/600006/kensei/assembly/'
LIST = ZONE = W + 'giinsyokai/senkyokubetu/index.html'


def roster():
    b, u = c.get(S, 'https://www.pref.yamagata.jp/kensei/assembly/giinsyokai/index.html')
    page = {}
    for l, t in c.links(b, u):
        if t.endswith('議員') and '/senkyokubetu/' in l:
            page[c.key(t)] = l
    b, u = c.get(S, ZONE)
    seats, ms, d = {}, [], None
    for r in c.rows(b):
        x = [c.text(y) for y in r]
        if len(x) >= 4 and x[1].isdigit():
            d = x[0]
            seats[d] = int(x[1])
        while x and not x[-1]:
            x.pop()
        if len(x) not in (2, 4) or not re.fullmatch(r'[ぁ-ゖー\s]+', x[-1]) or c.key(x[-2]) not in page:
            continue
        l = page.pop(c.key(x[-2]))
        p, _ = c.get(S, l)
        f = {c.text(k): v for k, v in re.findall(r'(?s)<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|<div id="tmp_inquiry")', p)}
        want(c.text(f['選挙区']).replace('選挙区', '') == d, (x, c.text(f['選挙区']), d))
        posts = [c.text(y) for y in re.split(r'(?i)<br\s*/?>|</p>', f['所属委員会'])]
        ms.append(member(l.rsplit('/', 1)[1][:-5], x[-2], x[-1], c.text(f['所属会派']), d, None, posts, l))
    want(sum(seats.values()) == 43 and not page, (seats, page))
    return seats, ms


def questions(ms):
    b, u = c.get(S, W + 'gikaikatsudou/association/tereikai-gaiyo.html')
    qs, ks = [], sorted({m['group'] for m in ms}, key=len, reverse=True)
    for l in dict.fromkeys(l for l, t in c.links(b, u) if re.fullmatch(r'\d+月定例会', t) and re.search('/r0[5-9]', l)):
        b, u = c.get(S, l)
        t = c.text(b)
        y, mo = re.search(r'令和(元|\d+)年(\d+)月定例会の概要', t).groups()
        if (reiwa(y), int(mo)) < (2023, 6):
            continue
        flat = re.sub(r'\s', '', t)
        n0 = len(qs)
        for p in dict.fromkeys(p for p, x in c.links(b, u) if re.search('代表質問|一般質問', x) and p.endswith('.pdf')):
            d = q = None
            for head, rs in tables(S, p):
                kind = re.search('代表質問|一般質問', head)
                for r in rs:
                    if len(r) != 6 or '氏' in r[3] and '名' in r[3]:
                        continue
                    m = re.match(r'(\d+)\s*[.月]\s*(\d+)', r[0])
                    if m:
                        d = date(reiwa(y), m[1], m[2])
                    if r[3].strip():
                        n = re.sub(r'\s', '', r[3])
                        g = [k for k in ks if re.sub(r'\s', '', k) + n in flat]
                        q = [d, kind[0], r[3], g[0] if g else '', [], p]
                        if not g:
                            print('  会派なし', y, mo, n)
                        qs.append(q)
                    q[4] += r[4].split('\n')
        print(y, mo, len(qs) - n0, sorted({(q[0], q[1]) for q in qs[n0:]}))
    return [question(d, k, n, g, outline(x), l) for d, k, n, g, x, l in qs]


if __name__ == '__main__':
    seats, ms = roster()
    finish(S, seats, ms, questions(ms), list=LIST, zone=ZONE, unit='回', ex='山形市',
           how='山形県議会のホームページの「定例会の概要」にある、質問のPDFにのっている題名を、そのまま集めました。', limit='2025年12月の質問は、公式のPDFが画像で文字を読みとれないため、入っていません。')
