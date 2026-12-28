"""岩手県議会。使い方: python -X utf8 scripts/pref/iwate.py"""
import re
import common as c
from kita import *

S, W = 'iwate', 'https://iwatekengikai.gijiroku.com/'
LIST, ZONE = W + 'g07_giinlistP.asp', W + 'g07_giinlist_senkyoku.asp'


def roster():
    b, u = c.get(S, LIST)
    who = {}
    for i, name, kana, dist, group in re.findall(r"(?s)<a href='g07_giinlistS\.asp\?SrchID=(\d+)'>([^<]+)</a>\s*[(（](.+?)[)）]<br />\s*選挙区：(.*?)<br />\s*所属会派：(.*?)<br />", b):
        who[i] = (name, kana, group)
    b, u = c.get(S, ZONE)
    seats, ms = {}, []
    for d, n, body in re.findall(r'(?s)<h2>([^（<]+)（[^）]*）選挙区\s*定数\((\d+)[^<]*</h2>(.*?)</ul>', b):
        seats[d] = int(n)
        for i in dict.fromkeys(re.findall(r'SrchID=(\d+)', body)):
            name, kana, group = who.pop(i)
            url = f'{W}g07_giinlistS.asp?SrchID={i}'
            p, _ = c.get(S, url)
            posts = []
            for r in c.rows(p[p.index('<h3>所属委員会'):]):
                if len(r) == 2 and '委員会' in c.text(r[0]):
                    posts += [c.text(x) for x in re.split(r'(?i)<br\s*/?>', r[1])]
            ms.append(member('g' + i, name, kana, group, d, None, posts, url))
    want(len(seats) == 14 and sum(seats.values()) == 48 and not who, (seats, who))
    return seats, ms


def questions():
    b, u = c.get(S, W + 'g07_Shitsumon.asp')
    qs = []
    for v, t in re.findall(r'<option value="(\d+)">([^<]*(?:定例会|臨時会))</option>', b):
        y, mo = re.match(r'令和(元|\d+)年(\d+)月', nk(t)).groups() if '令和' in t else ('1', '1')
        if (reiwa(y), int(mo)) < (2023, 6):
            break
        url = f'{W}g07_Shitsumon.asp?Sflg=2&kaigi={v}'
        p, n, seen = url, 1, 0
        while p:
            b, u = c.get(S, p)
            d = None
            for tr in re.findall(r'(?s)<tr\b[^>]*>(.*?)</tr>', b):
                h = re.search(r'kaigi_midashi2">(.*?)</td>', tr)
                if h:
                    m = re.search(r'令和(元|\d+)年(\d+)月(\d+)日', nk(h[1]))
                    d = date(reiwa(m[1]), m[2], m[3])
                m = re.search(r"(?s)<strong>(.*?)</strong><div class='comment3'>(.*?)</div>.*?<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*)</td>", tr)
                if not m:
                    continue
                seen += 1
                kind = c.text(m[3])
                ls = [x for x in lines(m[4]) if not re.fullmatch(r'[(].*(一括|一問一答|分割).*[)]', x)]
                if kind in ('一般質問', '代表質問') and ls:
                    qs.append(question(d, kind, m[1], c.text(m[2]), outline(ls), url))
                else:
                    print('  とばした', t, d, c.text(m[1]), kind, len(ls))
            n += 1
            p = next((l for l, x in c.links(b, u) if x == str(n) and 'iPageNum' in l), None)
        print(t, seen, end=' / ')
    return qs


if __name__ == '__main__':
    seats, ms = roster()
    finish(S, seats, ms, questions(), list=LIST, zone=ZONE, unit='回', ex='盛岡',
           how='岩手県議会のホームページの「一般質問通告」にのっている題名を、そのまま集めました。', limit='')
