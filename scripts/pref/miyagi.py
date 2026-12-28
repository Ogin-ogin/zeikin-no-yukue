"""宮城県議会。使い方: python -X utf8 scripts/pref/miyagi.py"""
import re
import common as c
from kita import *

S, W = 'miyagi', 'https://www.pref.miyagi.jp/site/kengikai/'
LIST, ZONE = W + '18meibo-gojuuon.html', W + '18meibo-kubetu.html'
IINKAI = [W + x + '.html' for x in 'somu kankyouhukushi keizai nousui kensetsu bunkei'.split()]


def roster():
    b, u = c.get(S, LIST)
    who = {}
    for l, t in c.links(b, u):
        m = re.fullmatch(r'(.+?)\s*\(([ぁ-ゖー\s]+)\)', t)
        if m:
            who[l] = m.groups()
    b, u = c.get(S, W + '18meibo-kaiha.html')
    group = {}
    for m in re.finditer(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|<div id="tmp_inquiry")', b):
        h = re.fullmatch(r'(.+?)\s*\((\d+)名\)', c.text(m[1]))
        if h:
            ls = [l for l, _ in c.links(m[2], u) if l in who]
            want(len(ls) == int(h[2]), (h[1], h[2], len(ls)))
            group.update({l: h[1] for l in ls})
    posts = {}
    b, u = c.get(S, W + 'cyousatokubetu.html')
    for p in IINKAI + [l for l, t in c.links(b, u) if t.endswith('調査特別委員会') and '過去' not in t and l != u]:
        b, _ = c.get(S, p)
        name = re.sub('の.*|について.*', '', c.text(re.search(r'(?s)<h1[^>]*>(.*?)</h1>', b)[1]))
        n = 0
        for role, x in re.findall(r'(?s)<li>\s*(委員長|副委員長|委員)\s*(.*?)</li>', b):
            x = c.key(re.sub(r'\(.*', '', c.text(x)))
            posts.setdefault(x, []).append(name + ('' if role == '委員' else f'({role})'))
            n += 1
        want(n > 4, (p, name, n))
    b, u = c.get(S, ZONE)
    seats, ms = {}, []
    for m in re.finditer(r'(?s)<h3[^>]*>(.*?)</h3>(.*?)(?=<h[23]|<div id="tmp_inquiry")', b):
        h = re.search(r'^(.+?)\s*\(定数:(\d+)名\)', c.text(m[1]))
        if not h:
            continue
        seats[h[1]] = int(h[2])
        for l, t in c.links(m[2], u):
            if l in who:
                name, kana = who[l]
                p, _ = c.get(S, l)
                f = {c.text(x[0]): c.text(x[1]) for x in c.rows(p) if len(x) == 2}
                want(f['選挙区'] == h[1], (name, f['選挙区'], h[1]))
                n = re.match(r'\d+', f['当選回数'])
                ms.append(member(re.sub('^meibo_', '', l.rsplit('/', 1)[1][:-5]), name, kana, group[l], h[1], int(n[0]) if n else None, posts.pop(c.key(name), []), l))
    want(sum(seats.values()) == 59 and len(ms) == len(who) == len(group), (seats, len(ms), len(who), len(group)))
    want(not posts, posts)
    return seats, ms


def questions():
    b, u = c.get(S, W + 'kakohonkaigi.html')
    b2, u2 = c.get(S, W + 'honkaigi.html')
    qs = []
    for l in dict.fromkeys(l for l, t in c.links(b2, u2) + c.links(b, u) if re.search(r'/shitsumon\d+\.html$', l)):
        if int(re.search(r'(\d+)\.html$', l)[1]) < 388:
            break
        b, _ = c.get(S, l)
        h = c.text(re.search(r'(?s)<title>(.*?)</title>', b)[1]).split(' - ')[0]
        y, mo = re.search(r'令和(元|\d+)年(\d+)月', h).groups()
        n0 = len(qs)
        for h2, body in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|<div id="tmp_inquiry")', b):
            kind = next((k for k in ('代表質問', '一般質問') if k in c.text(h2)), None)
            if not kind:
                continue
            d = None
            for r in c.rows(body):
                x = [c.text(z) for z in r]
                m = re.match(r'(\d+)月(\d+)日', x[0]) if x else None
                if m:
                    d = date(reiwa(y), m[1], m[2])
                    r, x = r[1:], x[1:]
                if x and re.search('午前|午後|開議|^$', x[0]) and len(x) == 4:
                    r, x = r[1:], x[1:]
                if len(x) >= 3 and x[0] not in ('質問日', '質問者') and x[-1]:
                    qs.append(question(d, kind, x[-3], x[-2], outline(lines(r[-1])), l))
                elif x and any(x) and x[0] != '質問日':
                    print('  とばした', h, x)
        print(h, len(qs) - n0)
    return qs


if __name__ == '__main__':
    seats, ms = roster()
    finish(S, seats, ms, questions(), list=LIST, zone=ZONE, unit='回', ex='青葉',
           how='宮城県議会のホームページの「質問者・質問要旨」にのっている題名を、そのまま集めました。', limit='')
