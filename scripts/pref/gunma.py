"""群馬県議会。使い方: python -X utf8 scripts/pref/gunma.py"""
from kanto import *
S, H = 'gunma', 'https://www.pref.gunma.jp/site/gikai/'
Z = H + '25704.html'


def members():
    b, _ = get(S, Z)
    ms, seats, d = [], {}, None
    for c in rows(b):
        if len(c) < 9 or '氏名' in c[1] and '選挙区' in c[0]:
            continue
        m = re.match(r'(.+?)\s*\((\d+)\)', text(c[0]))
        if m and len(c) == 10:
            d = m[1]
            seats[d] = int(m[2])
            c = c[1:]
        u, t = links(c[0], Z)[0]
        p, _ = get(S, u)
        q = re.search(r'(?s)現所属委員会.*?</h2>(.*?)<h2', p)
        posts = [x for x in (lines(q[1]) or [(0, '')])[0][1].split('、') if x] if q else []
        role = text(c[8])
        ms.append(dict(id=u.rsplit('/', 1)[1][:-5], name=t, kana=text(c[1]), group=text(c[3]), district=d, terms=int(re.search(r'\d+', text(c[2]))[0]), posts=([role] if role in ('議長', '副議長') else []) + posts, url=u))
    return seats, ms


def questions():
    out = []
    for y in (8, 7, 6, 5):
        b, u = get(S, H + 'list28.html')
        yl = next(h for h, t in links(b, u) if t == f'令和{y}年' and 'list28-' in h)
        b, u = get(S, yl)
        for v, t in links(b, u):
            if not re.search(r'発言通告|質問状況', t) or '順序' in t or not re.search(r'令和\d', t):
                continue
            p, _ = get(S, v)
            p = p[p.find('<h1'):]
            y2 = 2018 + int(re.search(r'令和(\d)', t)[1])
            for h, tb in re.findall(r'(?s)<h[23][^>]*>([^\n]*?)</h[23]>(.*?)(?=<h[23]|$)', p):
                m = re.search(r'一般質問日\s*(\d+)月(\d+)日', text(h))  # 「質疑日」は議案だけの質疑なので入れない
                if not m:
                    if '<table' in tb and '質疑日' not in text(h):
                        print('  日付がない', v, text(h)[:50])
                    continue
                d = f'{y2}-{int(m[1]):02d}-{int(m[2]):02d}'
                if d < '2023-04-30':
                    continue
                cur = None
                for c in rows(tb):
                    x = [text(z) for z in c]
                    if x and x[0] == '発言者' or not x:
                        continue
                    if len(x) >= 5:
                        cur = dict(date=d, kind='一般質問', name=x[0], group=x[1], ls=[], url=v)
                        out.append(cur)
                        c = c[3:]
                    if cur:
                        cur['ls'] += lines(c[0])
    for q in out:
        q['items'], left = outline(q.pop('ls'))
        if left:
            print('  残り', q['url'], q['name'], left[:3])
    return out


if __name__ == '__main__':
    seats, ms = members()
    qs = tie(ms, questions())
    save(S, seats, ms, qs, dict(list=H + 'list19-44.html', zone=Z, asof='2026-12-28', unit='回', ex='前橋市', span=span(qs),
         how='県議会のホームページの「発言通告」「質疑及び一般質問状況」から、本会議で質問する前に届け出た題名を集めました。群馬県議会は代表質問と分けずに「質疑及び一般質問」としているので、すべて一般質問に入れています。', limit='議案だけをたずねる「質疑」の日の分は、入っていません。'))
