"""和歌山県議会の公式ページから data/giin/wakayama.json を作る。使い方: python -X utf8 scripts/pref/wakayama.py"""
import re, sys
import common as c

S = 'wakayama'
B = 'https://www.pref.wakayama.lg.jp/prefg/200100/cms/'
LIST, ZONE, COMM, QLIST = B + 'd00213193.html', B + 'd00213187.html', B + 'd00155208.html', B + 'd00154756.html'
TODAY = '2026-12-28'
A = re.compile(r'(?s)<a [^>]*href="/prefg/200100/cms/(d\d+)\.html"[^>]*>(.*?)</a>')


def article(url):
    b = re.sub(r'(?s)<!--.*?-->', '', c.get(S, url)[0])
    return b[b.index('class="article"'):b.index('class="page-top"')]


def members():
    posts = {}
    b = article(COMM)
    b = b[b.index('name="jyounin"'):]
    for h, body in re.findall(r'(?s)<h[23][^>]*>(.*?)</h[23]>(.*?)(?=<h[23]|$)', b):
        h = re.sub(r'\(.*', '', c.text(h)).strip()
        for t in re.findall(r'(?s)<table.*?</table>', body):
            head = []
            for tr in re.findall(r'(?s)<tr\b.*?</tr>', t):
                th = [c.text(x) for x in re.findall(r'(?s)<th\b[^>]*>(.*?)</th>', tr)]
                td = re.findall(r'(?s)<td\b[^>]*>(.*?)</td>', tr)
                if th and not td:
                    head = th
                for i, x in enumerate(td):
                    for m in A.finditer(x):
                        if c.text(m[2]):
                            r = head[i] if i < len(head) else ''
                            posts.setdefault(m[1], []).append(h + (f'({r})' if '委員長' in r else ''))
    seats, out = {}, []
    for h, body in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|$)', article(ZONE)):
        m = re.match(r'(.+?)選挙区\(定数(\d+)人\)', c.text(h))
        if not m:
            sys.exit(f'地区が読めない {h}')
        seats[m[1]] = int(m[2])
        for r in c.rows(body):
            a = [x for x in (A.search(y) for y in r) if x and c.text(x[2])]
            if not a:
                continue
            n = re.fullmatch(r'(.+?) ?\((.+?)\)', c.text(a[0][2]))
            i = a[0][1]
            out.append(dict(id=i, name={'岩永淳志': '岩永 淳志'}.get(n[1].strip(), n[1].strip()), kana=n[2].strip(), group=c.text(r[-2]).strip('()'), district=m[1],
                            terms=int(re.match(r'(\d+)回', c.text(r[-1]))[1]), posts=posts.get(i, []), url=B + i + '.html'))
    return seats, out


def questions(ms):
    ids = {c.key(m['name']): m for m in ms}
    out, odd = [], []
    b = article(QLIST)
    for y, body in re.findall(r'(?s)<h2[^>]*>[^<]*?令和(\d+)年</h2>(.*?)(?=<h2|$)', b):
        for u, t in c.links(body, QLIST):
            if not int(y) >= 5 or (int(y) == 5 and t.startswith('2月')):
                continue
            for h, body2 in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|$)', article(u)):
                d = re.search(r'令和(\d+)年(\d+)月(\d+)日.*本会議', c.text(h).replace(' ', ''))
                if not d:
                    continue
                date = f'{int(d[1]) + 2018}-{int(d[2]):02d}-{int(d[3]):02d}'
                for r in c.rows(body2):
                    w = re.match(r'(.+?) ?議員 ?\((.+?)\)', c.text(r[0])) if len(r) == 2 else None
                    if not w or '所属会派' in w[2]:
                        if '休憩' not in c.text(' '.join(r)) and '質問議員' not in c.text(' '.join(r)):
                            odd.append((date, c.text(' '.join(r))[:80]))
                        continue
                    it, last = [], None  # last: 'main' は大きな項目のすぐあと、'sub' は小さな項目のあと
                    for ln in re.split(r'(?i)<br\s*/?>|</?p\b[^>]*>|</?div\b[^>]*>|</?li\b[^>]*>|</?h\d\b[^>]*>', r[1]):
                        x = c.text(re.sub(r'(?i)</?(?:b|strong|span|font|u)\b[^>]*>', '', ln))  # 題名の途中の太字の印で、空白が入らないように
                        m = re.match(r'(\d+)[ .、]*(.+)', x)
                        if m and int(m[1]) == len(it) + 1:
                            it.append(m[2])
                            last = 'main'
                        elif re.match(r'\(|・|[①-⑳]|[アイウエオ] ', x):
                            last = 'sub'
                        elif x and last == 'main':  # 題名のつづき
                            it[-1] += x
                            odd.append((date, w[1], 'つづき', it[-1]))
                        elif x and last is None and not it:  # 番号のない1つだけの項目
                            it.append(x)
                            last = 'main'
                        elif x:
                            odd.append((date, w[1], x))
                    m = ids.get(c.key(w[1]))
                    out.append(dict(date=date, kind='一般質問', name=m['name'] if m else w[1].strip(), group=w[2].strip(), items=it, url=u, member=m['id'] if m else ''))
    # 名字と名前の間があいていない所は、公式のほかの回の書き方にそろえる
    full = {'中本浩精': '中本 浩精', **{c.key(q['name']): q['name'] for q in out if ' ' in q['name']}}
    for q in out:
        q['name'] = full.get(c.key(q['name']), q['name'])
    return out, odd


if __name__ == '__main__':
    seats, ms = members()
    qs, odd = questions(ms)
    if '-v' in sys.argv:
        for m in ms:
            print(m)
        for q in qs:
            print(q['date'], q['name'], q['group'], q['member'], len(q['items']), q['items'][-1:])
        for o in odd:
            print('ODD', o)
    ds = sorted(q['date'] for q in qs)
    f = lambda d: f'{d[:4]}年{int(d[5:7])}月'
    c.save(S, seats, ms, qs, dict(
        list=LIST, zone=ZONE, asof=TODAY, unit='回', ex='和歌山市', span=f'{f(ds[0])}から{f(ds[-1])}まで',
        how='和歌山県議会の公式サイトにある、定例会ごとの「質疑・一般質問項目」のページから、大きな項目の題名を集めました。質問する前に出された予定の項目なので、当日の質問とは少しちがうことがあります。',
        limit='予算特別委員会での質問は、入っていません。'))
