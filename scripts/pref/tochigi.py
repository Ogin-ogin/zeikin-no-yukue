"""栃木県議会。使い方: python -X utf8 scripts/pref/tochigi.py"""
from kanto import *
S, H = 'tochigi', 'https://www.pref.tochigi.lg.jp'
B = H + '/p01/assembly/giin/meibo/'
Z = B + 'meibosenkyokuyobi.html'
Y = H + '/p01/assembly/teireikai/teireikai/'


def members():
    b, _ = get(S, Z)
    ms, seats = [], {}
    for h, sec in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|$)', b):
        m = re.match(r'(.+?)選挙区\(定数(\d+)(?:\(欠員(\d+)\))?\)$', text(h))
        if not m:
            continue
        seats[m[1]] = int(m[2])
        us = [(u, t) for u, t in links(sec, Z) if u.startswith(B) and t and 'meibo' not in u.rsplit('/', 1)[1]]
        assert len(us) == int(m[2]) - int(m[3] or 0), (m[0], us)
        for u, t in us:
            p, _ = get(S, u)
            f, k0, lead = {}, '', []
            for c in rows(p):
                x = [text(y) for y in c]
                if len(c) == 2 and '<img' in c[0]:
                    k0 = x[1]
                elif len(c) == 2:
                    f[x[0]] = c[1]
            assert text(f['選挙区']) == m[1], (t, text(f['選挙区']))
            posts = [text(x) for x in re.split(r'(?i)</p>|<br\s*/?>', f['所属委員会等'])]
            ms.append(dict(id=u.rsplit('/', 1)[1][:-5], name=t, kana=k0, group=text(f['会派']), district=m[1], terms=int(re.search(r'(\d+)期', text(f['期数']))[1]), posts=[x for x in posts if x], url=u))
    return seats, ms


def pages():
    """年度のページ → 会議ごとの質疑・質問のページ。[(会議のページ, 年度)]"""
    out = []
    for y, f in ((5, 'reiwa5nendogikai'), (6, 'r6gikai'), (7, 'r7gikai'), (8, 'r8gikai')):
        b, u = get(S, f'{Y}{f}.html')
        for v, t in links(b, u):
            if re.search(r'質疑.{0,2}質問', t) and (v, 2018 + y) not in out:
                out.append((v, 2018 + y))
    return out


def questions():
    out, seen = [], set()
    for u, fy in pages():
        b, _ = get(S, u)
        daihyo = set()  # 会議のページの表に「(代表)」とある人
        d = None
        for c in rows(b):
            x = [text(y) for y in c]
            m = re.match(r'(\d+)月(\d+)日', x[0]) if x else None
            if m:
                d = (int(m[1]), int(m[2]))
            for i, y in enumerate(x):
                if '代表' in y and i and d:
                    daihyo.add((d, key(x[i - 1])))
        ls = [(v, t) for v, t in links(b, u) if re.search(r'\d+月\d+日', t) and re.search(r'shitsumon|kai\d|koumoku', v) and not v.endswith('.pdf')]
        if not ls:
            print('  項目のページがない', u)
        for v, t in ls:
            if v in seen:
                continue
            seen.add(v)
            p, _ = get(S, v)
            h1 = text(re.search(r'(?s)<h1[^>]*>(.*?)</h1>', p)[1]) if '<h1' in p else ''
            m = re.search(r'(\d+)月(\d+)日', h1)
            if '予算特別委員会' in h1:  # 委員会の質疑は、本会議の質問ではない
                continue
            if not m:  # 県のサイトから消えている(404)ページ
                print('  ページがない', t, v); continue
            mo, da = int(m[1]), int(m[2])
            for h, sec in re.findall(r'(?s)<h[2-4][^>]*>(.*?)</h[2-4]>(.*?)(?=<h[2-4]|お問い合わせ|$)', p):
                n = re.match(r'(.+?)\s*\((.+)\)$', text(h))
                if not n:
                    if text(sec) and 'お問い合わせ' not in text(h) and text(h):
                        print('  よめない見出し', v, text(h)[:60])
                    continue
                it, left = outline(lines(sec))
                if left:
                    print('  残り', v, n[1], left[:3])
                out.append(dict(date=f'{fy + (mo < 4)}-{mo:02d}-{da:02d}', kind='代表質問' if ((mo, da), key(n[1])) in daihyo or '代表' in n[2] else '一般質問', name=n[1], group=re.sub(r'\s*[(・]?代表\)?$', '', n[2]), items=it, url=v))
    return out


if __name__ == '__main__':
    seats, ms = members()
    qs = tie(ms, questions())
    save(S, seats, ms, qs, dict(list=B + 'meibo50yobi.html', zone=Z, asof='2026-12-28', unit='期', ex='足利市', span=span(qs),
         how='県議会のホームページの「質問項目一覧」から、本会議の質疑・質問の題名を集めました。会派を代表した質問は代表質問、ほかは一般質問としています。', limit='2023年9月と2024年の分は全部、2023年6月と12月の分は一部が、県のホームページのページがなくなっていて、入っていません。'))
