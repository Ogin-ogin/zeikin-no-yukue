"""青森県議会。使い方: python -X utf8 scripts/pref/aomori.py"""
import io, re
import common as c
from kita import *

S, W = 'aomori', 'https://www.pref.aomori.lg.jp/soshiki/gikai/'
LIST, ZONE = W + 'giin-gojuon_05.html', W + 'giin-senkyoku.html'


def roster():
    b, u = c.get(S, ZONE)
    seats, at = {}, {}
    for r in c.rows(b):
        x = [c.text(y) for y in r]
        m = re.match(r'\(\d+\)(.+)', x[0]) if len(x) == 4 else None
        if m:
            seats[m[1]] = int(re.match(r'\d+', x[2])[0])
            for l, _ in c.links(r[3], u):
                at[l] = m[1]
    want(len(seats) == 16 and sum(seats.values()) == 48, seats)
    ms, (b, u) = [], c.get(S, LIST)
    for r in c.rows(b):
        if len(r) != 4 or '<a' not in r[0] or '回' not in r[3]:
            continue
        (url, n), = c.links(r[0], u)
        name, kana = re.match(r'(.+?)\s*\((.+?)\)', n).groups()
        p, _ = c.get(S, url)
        f = {c.text(x[0]): x[1] for x in c.rows(p) if len(x) == 2}
        want(c.text(f['選挙区']) == at[url] == c.text(r[2]) and c.text(f['所属会派']) == c.text(r[1]), (name, c.text(f['選挙区']), at[url], c.text(r[1])))
        posts = [c.text(x) for k in ('常任委員会', 'その他') for x in re.split(r'(?i)<br\s*/?>', f.get(k, ''))]
        i = re.sub(r'^giin_|_\d+$', '', url.rsplit('/', 1)[1][:-5])
        ms.append(member(i, name, kana, c.text(r[1]), at[url], int(re.match(r'\d+', c.text(r[3]))[0]), posts, url))
    want(len(ms) == len(at), (len(ms), len(at)))
    return seats, ms


def left(url):
    """通告のPDFの行。右の「答弁を求める人」の列は位置で落とす。"""
    import pdfplumber
    with pdfplumber.open(io.BytesIO(c.raw(S, url)[0])) as p:
        for g in p.pages:
            xs = [w['x0'] for w in g.extract_words() if w['x0'] > g.width * .68 and re.match('知事|〃|教育長|関係部長|警察本部長|病院|公安委員|選挙管理', w['text'])]
            x = min(xs, default=g.width) - 2
            yield from (circle(y['text']) for y in g.filter(lambda o: o['object_type'] != 'char' or o['x0'] < x).extract_text_lines())


def questions():
    b, u = c.get(S, W + 'katsudo-honkaigi.html')
    qs = []
    for l, t in dict.fromkeys(c.links(b, u)):
        m = re.fullmatch(r'令和(元|\d+)年(\d+)月第(\d+)回定例会', t)
        if not m or not 314 <= int(m[3]) <= 328:
            continue
        b, v = c.get(S, l)
        n0, y = len(qs), reiwa(m[1])
        for p in dict.fromkeys(p for p, x in c.links(b, v) if re.match('一般質問', x) and p.endswith('.pdf')):
            d = q = None
            for x in left(p):
                h = re.match(r'\s*○\s*(\d+)月\s*(\d+)日', x)
                w = re.match(r'\s*[IVXl]+\s*(\S.{0,14}?)\s*議員\s*$', x)
                if h:
                    d, q = date(y, h[1], h[2]), None
                elif '通告内' in x or re.fullmatch(r'[\s\-\d]*', x):
                    continue
                elif w:
                    q = [d, w[1], [], p]
                    qs.append(q)
                elif q:
                    q[2].append(x)
                else:
                    print('  とばした', x)
        print(t, len(qs) - n0, sorted({q[0] for q in qs[n0:]}))
    return [question(d, '一般質問', n, '', outline(x), l) for d, n, x, l in qs]


if __name__ == '__main__':
    seats, ms = roster()
    finish(S, seats, ms, questions(), list=LIST, zone=ZONE, unit='回', ex='青森市',
           how='青森県議会のホームページの「一般質問の質問者及び通告内容」のPDFにのっている題名を、そのまま集めました。質問したときの会派は、PDFに書かれていないので入れていません。', limit='')
