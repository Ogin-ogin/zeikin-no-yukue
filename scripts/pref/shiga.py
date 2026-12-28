"""滋賀県議会 → data/giin/shiga.json。使い方: python -X utf8 scripts/pref/shiga.py"""
import re, sys
from common import get, key, links, save, text
from daimoku import clean, items, lines

S, B = 'shiga', 'https://www.shigaken-gikai.jp/'
LIST, ZONE, Q = B + 'g07_giinlistP.asp', B + 'g07_giinlist_senkyoku.asp', B + 'g07_Shitsumon.asp'


def roster():
    seats, ms, post = {}, [], {}
    c = get(S, B + 'g07_Committee.asp')[0]
    for h, b in re.findall(r'(?s)<h3[^>]*>(.*?)</h3>(.*?)(?=<h[23]|\Z)', c):
        n = re.sub(r'\s*\(委員定数.*', '', text(h))
        for i, r in re.findall(r'(?s)SrchID=(\d+)"><img[^>]*>(.*?)</a>', b):
            r = re.search(r'\(([^()]*)\)$', text(r))
            post.setdefault(i, []).append(n + ('' if not r or r[1] == '委員' else f'({r[1]})'))
    zone = {}
    for h, b in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|\Z)', get(S, ZONE)[0]):
        m = re.match(r'(.+?)選挙区\s*定数\((\d+)人\)', text(h))
        if m:
            seats[m[1]] = int(m[2])
            for i in re.findall(r'SrchID=(\d+)', b):
                zone[i] = m[1]
    # 住所や電話の行は読まない
    for i, n, f in re.findall(r"(?s)<a href='g07_giinlistS\.asp\?SrchID=(\d+)'>(.*?)</a>(.*?)</td>", get(S, LIST)[0]):
        ls = lines(f)
        g = {x.split(':')[0]: x.split(':', 1)[1].strip() for x in ls[1:]}
        assert g['選挙区'] == zone[i], (n, g)
        ms.append(dict(id='g' + i, name=clean(text(n)), kana=re.fullmatch(r'\((.+)\)', ls[0])[1], group=g['所属会派'], district=g['選挙区'],
                       terms=int(g['期数'].rstrip('期')), posts=post.get(i, []), url=B + 'g07_giinlistS.asp?SrchID=' + i))
    assert len(ms) == len(zone)
    return seats, ms


def questions(ms):
    who = {key(m['name']): m for m in ms}
    qs, log, kinds = [], [], {}
    op = re.findall(r'<option value="(\d+)">\s*令和\s*(\d+)年\s*(\d+)月[^<]*会議', get(S, Q)[0])
    for v, y, mon in op:
        if (int(y), int(mon)) < (5, 4):
            continue
        for page in range(1, 9):
            url = f'{Q}?Sflg=1&smode=4&kensu=50&kaigi={v}' + (f'&iPageNum={page}' if page > 1 else '')
            b, _ = get(S, url)
            day, n = None, 0
            for tr in re.findall(r'(?s)<tr\b[^>]*>(.*?)</tr>', b):
                m = re.search(r'kaigi_midashi2">(.*?)</td>', tr, re.S)
                if m:
                    d = re.search(r'令和(\d+)年(\d+)月(\d+)日', text(m[1]))
                    day = f'{2018 + int(d[1])}-{int(d[2]):02d}-{int(d[3]):02d}'
                    continue
                c = re.findall(r'(?s)<td\b[^>]*>(.*?)</td>', tr)
                if len(c) != 4 or '<strong>' not in c[1]:
                    continue
                n += 1
                k = text(c[2])
                kinds[k] = kinds.get(k, 0) + 1
                if k not in ('代表質問', '一般質問'):
                    continue
                name, g = clean(text(re.search(r'(?s)<strong>(.*?)</strong>', c[1])[1])), re.search(r"(?s)<div class='comment3'>(.*?)</div>", c[1])
                it = items(lines(c[3]), log)
                if not it:
                    print('題名なし', day, name); continue
                w = who.get(key(name))
                qs.append(dict(date=day, kind=k, name=w['name'] if w else name, group=text(g[1]) if g else '', items=it, url=f'{Q}?Sflg=1&smode=4&kensu=50&kaigi={v}' + (f'&iPageNum={page}' if page > 1 else ''), member=w['id'] if w else ''))
            if f'iPageNum={page + 1}' not in b:
                break
    print(kinds)
    return qs, log


if __name__ == '__main__':
    seats, ms = roster()
    qs, log = questions(ms) if 'roster' not in sys.argv else ([], [])
    if 'log' in sys.argv:
        for x in log: print(x)
        print('名簿にない', {q['name'] for q in qs if not q['member']})
    save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='期', ex='大津市', span='2023年6月から2026年12月まで' if qs else '',
         how='滋賀県議会のホームページの「質疑・質問要旨一覧」から、代表質問と一般質問を集めました。', limit='質疑は入れていません。'))
