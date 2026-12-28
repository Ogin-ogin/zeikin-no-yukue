"""北海道議会。使い方: python -X utf8 scripts/pref/hokkaido.py (区ごとの定数の表を読むのに pdfplumber が必要)"""
import io, re
import common as c
from kita import *

S, W = 'hokkaido', 'https://www.gikai.pref.hokkaido.lg.jp'
LIST = W + '/meibo/pdf-index.html'


def roster():
    b, u = c.get(S, W + '/meibo/')
    pdf = next(l for l, t in c.links(b, u) if '選挙区別・会派別' in t)
    import pdfplumber
    seats, at = {}, {}
    with pdfplumber.open(io.BytesIO(c.raw(S, pdf)[0])) as p:
        for r in p.pages[0].extract_table()[1:]:
            d = re.sub(r'\s', '', nk(r[0])).replace('〃', '札幌市')
            if d == '計':
                want(sum(seats.values()) == int(r[1]), '定数の合計')
                break
            seats[d] = int(r[1])
            for x in r[2:]:
                for n in nk(x or '').split('\n'):
                    if n.strip():
                        at[c.key(re.sub(r'\s*\d+$', '', n))] = d
    b, u = c.get(S, LIST)
    t = '\n'.join(c.pdf_text(S, l) for l in dict.fromkeys(l for l, _ in c.links(b, u) if l.endswith('.pdf')))
    ms = []
    for name, kana, group, dist, terms, body in re.findall(
            r'(?m)^ ?([^\n()]{2,14}?)\s*\(([ぁ-ゖー\s]+)\)\s*\n(?:\s*※[^\n]*補選\s*\n)?\s*(\S+)\s+(\S+?)選出\s*\n\s*当選\s*(\d+)\s*回\s*\n(?=((?:.*\n){10}))', re.sub(r'[ \t]+', ' ', t).replace('\r', '') + '\n' * 10):
        posts = []
        for x in map(str.strip, body.split('\n')):
            if re.match('住所|Tel|Fax|URL|E-mail|モットー', x):
                break
            if x and posts and (x == '長' or not re.search('(委員|長)$', posts[-1])):
                posts[-1] += x
            elif x:
                posts.append(x)
        d = at.pop(c.key(name), '')
        want(d and dist.replace('地域', '') in d, (name, dist, d))
        ms.append(member(romaji(sq(kana)), name, kana, group, d, int(terms), posts, LIST))
    want(not at, ('五十音の名簿にいない人', at))
    return seats, ms


def questions():
    b, u = c.get(S, W + '/honkaigi/32honkaigi/')
    ses = sorted({l for l, t in c.links(b, u) if re.search(r'/32honkaigi/\d+-\d[tr]/$', l)})
    qs, seen = [], set()
    for v in ses:
        b, u = c.get(S, v)
        n0 = len(qs)
        for l, t in c.links(b, u):
            m = re.match(r'令和\S+?\((\d{4})年\)\s*(\d+)月\s*(\d+)日の本会議', t)
            if not m or l in seen:
                continue
            seen.add(l)
            b2, _ = c.get(S, l)
            kind, q = None, None
            for x in lines(b2[b2.index('議事日程'):].split('</article>')[0]):
                k = re.fullmatch(r'(?:\d+\s*[.．]\s*)?(代表質問|一般質問)(?:\s*\(.*\))?', x)
                w = re.match(r'(?:\d+\s*番)?\s*(\S[^()]{1,14}?)\s*議員\s*\((.+?)\)$', x)
                if k:
                    kind, q = k[1], None
                elif w and kind:
                    q = [date(*m.groups()), kind, w[1], w[2], [], l]
                    qs.append(q)
                elif re.match(r'答弁|再質問|再々質問|[=＝]|休憩|散会|◎|[(].*(宣告|終結).*[)]|日程第', x):
                    q = None
                elif q:
                    q[4].append(x)
                elif re.search('議員', x) and kind and '質疑' not in x:
                    print('  とばした', l[-20:], x[:60])
        print(v.split('/')[-2], len(qs) - n0, sorted({(q[0][5:], q[1][:2]) for q in qs[n0:]}))
    for q in qs:
        if not q[4]:
            print('  題名なし', q)
    return [question(d, k, n, g, outline(x), l) for d, k, n, g, x, l in qs if x]


if __name__ == '__main__':
    seats, ms = roster()
    finish(S, seats, ms, questions(), list=LIST, zone=W + '/meibo/index.html', unit='回', ex='札幌市中央区',
           how='北海道議会のホームページの、日ごとの「本会議」のページにのっている題名を、そのまま集めました。', limit='')
