"""秋田県議会。使い方: python -X utf8 scripts/pref/akita.py"""
import csv, io, re
import common as c
from kita import *

S, W = 'akita', 'https://pref.akita.gsl-service.net/doc/'
LIST = W + '2018042300017/'


def roster():
    b, u = c.get(S, LIST)
    seats = {d: int(n) for d, n in re.findall(r'(\S+郡|\S+市)\s*\((\d+)人\)', c.text(b))}
    want(sum(seats.values()) == 41, seats)
    ms = []
    t = c.raw(S, next(l for l, _ in c.links(b, u) if l.endswith('.csv')))[0].decode('utf-8-sig')
    for r in csv.reader(io.StringIO(t)):
        if len(r) < 8 or not r[4].strip().isdigit():
            continue
        # 「工 藤 嘉 範」「加賀屋 千鶴子」のように、姓と名の字数で字の間があけてある。3字の姓・名は続けて書かれている
        x, y = r[0].replace('\u3000', ' ').strip(), nk(r[0]).split()
        if re.search(r'\S {3}\S', x):
            name = ' '.join(re.sub(' ', '', z) for z in x.split('   '))
        elif len(y) == 4:
            name = y[0] + y[1] + ' ' + y[2] + y[3]
        else:
            name = ' '.join(y) if len(y) == 2 else y[0] + ' ' + y[1] + y[2] if len(y[0]) > 1 else y[0] + y[1] + ' ' + y[2]
        kana = sq(r[1]) + ' ' + sq(r[2])
        ms.append(member(romaji(kana), name, kana, r[5], sq(r[3]), int(r[4]), r[6:8], LIST))
    want(len(ms) == 41 and all(c.key(m['name']) in re.sub(r'\s', '', ' '.join(map(c.key, c.text(b).split()))) for m in ms), len(ms))
    return seats, ms


def questions():
    b, u = c.get(S, W + '2018051000014/')
    b2, u2 = c.get(S, W + '2018051000021/')
    i = b2.index('id="R5"')
    ls = [x for x in c.links(b, u) + c.links(b2[i:b2.index('id="R4"')], u2) if re.fullmatch(r'\d+月議会', x[1])]
    qs = []
    for l, t in ls:
        l = l.replace('http://', 'https://')
        n0, d, q, kinds = len(qs), None, None, set()
        for head, rs in tables(S, l):
            m = re.search(r'令和\s*(元|\d+)\s*年\s*(\d+)\s*月\s*(\d+)\s*日', head)
            if m:
                d, q = date(reiwa(m[1]), m[2], m[3]), None
            k = re.search('代表質問|一般質問', head)
            kinds |= {k[0]} if k else set()
            for r in rs:
                r = r + [''] * (4 - len(r))
                if re.sub(r'\s', '', r[0]) == '氏名':
                    continue
                if r[0].strip():
                    q = [d, kinds and k and k[0], r[0], r[1], [], l]
                    qs.append(q)
                x = r[2].split('\n')  # 2行にわたる題名は、番号が真ん中の行にある
                n = next((y for y in x if re.fullmatch(r'\s*\d+\s*', y)), None)
                if n:
                    x.remove(n)
                    x[0] = n + ' ' + x[0]
                q[4] += x
        print(l.rsplit('/', 1)[1], t, len(qs) - n0, kinds, sorted({q[0] for q in qs[n0:]}))
        if d < '2023-06':
            del qs[n0:]
    return [question(d, k or '一般質問', n, g, outline(x), l) for d, k, n, g, x, l in qs]


if __name__ == '__main__':
    seats, ms = roster()
    finish(S, seats, ms, questions(), list=LIST, zone=LIST, unit='回', ex='秋田市',
           how='秋田県議会のホームページの「代表・一般質問の項目」のPDFにのっている題名を、そのまま集めました。', limit='')
