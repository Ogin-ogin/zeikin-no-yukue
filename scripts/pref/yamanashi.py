"""山梨県議会の公式ページから data/giin/yamanashi.json を作る。使い方: python -X utf8 scripts/pref/yamanashi.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
import parts_chubu as z
S = 'yamanashi'
B = 'https://www.pref.yamanashi.jp/gikaisom'
LIST, ZONE = B + '/kaihabetu_meibo.html', B + '/senkyokubetu_meibo.html'


def members():
    posts = {}
    b, u = c.get(S, LIST)
    for r in c.rows(b):
        if c.links(' '.join(r), u):
            posts[c.key(c.links(' '.join(r), u)[0][1])] = [c.text(r[-1])] if '委員会' in c.text(r[-1]) else []
    b, u = c.get(S, ZONE)
    seats, ms, d = {}, [], ''
    for r in c.rows(b):
        # 名簿は欠員の行も空けてある。1行=定数1
        if len(r) == 6:
            d = c.text(r[0])
            r = r[1:]
        if len(r) != 5 or not d or d == '選挙区':
            continue
        seats[d] = seats.get(d, 0) + 1
        ln = c.links(r[1], u)
        if not ln:
            continue
        url, name = ln[0]
        ms.append(dict(id=re.search(r'/([^/]+)\.html', url)[1], name=name, kana=c.text(r[1]).replace(name, '').strip(), group=c.text(r[4]), district=d,
                       terms=int(c.text(r[2])), posts=posts[c.key(name)], url=url))
    return seats, ms


def questions():
    qs = []
    b, u = c.get(S, B + '/teireikainaiyo_index.html')
    for page, t in dict(c.links(b, u)).items():
        m = re.fullmatch(r'令和(\d+)年(\d+)月定例会', t)
        if not m or (int(m[1]), int(m[2])) < (5, 6):
            continue
        url = next(h for h, x in c.links(*c.get(S, page)) if '一般質問項目' in x)
        p, _ = c.get(S, url)
        d = kind = now = None
        for tag, x in re.findall(r'(?is)<(h[1-4]|p|li)\b[^>]*>(.*?)</\1>', p):
            x = c.text(x)
            if tag[0] == 'h':
                now = None
                k = re.search(r'(\d+)月(\d+)日', x)
                d = z.day(2018 + int(m[1]), k[1], k[2]) if k else d
                kind = x if x in ('代表質問', '一般質問') else kind
                n = re.match(r'(.+?)\s*(\S+ \S+?)\s*(?:\(\s*令和.*)?$', x)
                if tag == 'h4' and n and d and kind:
                    now = []
                    qs.append(dict(date=d, kind=kind, name=n[2], group=n[1], items=now, url=url))
            elif now is not None and x and not re.match('録画配信|現在、情報はありません', x):
                now.append(x)
    for q in qs:
        q['items'] = z.outline(q['items'])
    return qs


if __name__ == '__main__':
    seats, ms = members()
    qs = z.link(ms, questions())
    c.save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='甲府市', span='2023年6月から2026年12月まで',
           how='県議会のページにある「代表・一般質問項目一覧」から、質問の題名を集めました。', limit=''))
