"""鳥取県議会の公式ページから data/giin/tottori.json を作る。使い方: python -X utf8 scripts/pref/tottori.py"""
import re, sys
import common as c

S = 'tottori'
B = 'https://www.pref.tottori.lg.jp/'
LIST, GROUP, ABOUT, SESS = B + '75928.htm', B + '88585.htm', B + '75929.htm', B + '87621.htm'
TODAY = '2026-12-28'
SPLIT = r'(?i)<br\s*/?>|</?(?:p|div|li|ul|ol|h\d)\b[^>]*>'
MARK = (('K', r'[一二三四五六七八九十]+[ 、.]\s*'), ('N', r'\d+ ?[.、・ ]\s*'), ('n', r'\d+(?=[^\d年月])'), ('P', r'\(\d+\)\s*'),
        ('C', r'[①-⑳]\s*'), ('O', r'[○〇◯◎●■◆□◇]\s*'), ('D', r'[・]\s*'))


def pane(b):
    b = re.sub(r'(?s)<!--.*?-->', '', b)
    i = b.index('>', b.index('id="ContentPane"')) + 1
    return b[i:b.rindex('<', i, b.index('id="FooterPane"'))]


def flat(x):
    """文の途中のかざりのタグは、空白を入れずにとる。"""
    return c.text(re.sub(r'(?i)</?(?:span|font|strong|b|u|em|a)\b[^>]*>', '', x))


def members():
    m = re.search(r'\(2\)選挙区及び各選挙区において選挙すべき議員の数 (.+?) 会派', c.text(c.get(S, ABOUT)[0]))
    seats = {d: int(n) for d, n in re.findall(r'([^、\d ]+?)(\d+)人', m[1])}
    info, g = {}, ''
    for h, tr in re.findall(r'(?s)<h[23][^>]*>(.*?)</h[23]>|<tr\b[^>]*>(.*?)</tr>', pane(c.get(S, GROUP)[0])):
        if h:
            g = c.text(h)
            continue
        r = [c.text(x) for x in re.findall(r'(?s)<t[dh]\b[^>]*>(.*?)</t[dh]>', tr)]
        if len(r) >= 3 and r[-1] in seats:
            info[c.key(r[-3])] = (g, int(r[-2]), r[-1])
    out = []
    b = pane(c.get(S, LIST)[0])
    for i, t, st in re.findall(r'(?s)href="/item/(\d+)\.htm#itemid\d+">(.*?)</a>\s*</h2>.*?<p class="Status"[^>]*>(.*?)</p>', b):
        n = re.fullmatch(r'(.+?) ?\((.+?)\)', c.text(t))
        cat = [c.text(x) for x in re.findall(r'(?s)<a\b[^>]*>(.*?)</a>', st)]
        g, terms, d = info.pop(c.key(n[1]))
        if d + '選挙区' not in cat:
            sys.exit(f'地区がちがう {n[1]} {d} {cat}')
        out.append(dict(id=i, name=n[1].strip(), kana=n[2].strip(), group=g, district=d, terms=terms,
                        posts=[x for x in cat if x.endswith('委員会')], url=f'{B}item/{i}.htm'))
    if info:
        sys.exit(f'名簿にない {info}')
    ds = list(seats)
    out.sort(key=lambda m: ds.index(m['district']))
    return seats, out


def mark(s):
    for n, p in MARK:
        m = re.match(p, s)
        if m:
            return n, s[m.end():]
    return '', s


def titles(lines):
    """いちばん大きな見出しの行だけをえらぶ。【 】は答える人なので、題名からはとる。"""
    ls = [(*mark(s), '【' in s) for s in lines]
    top = ls[0][0]
    if not top:
        marks = [m for m, _, _ in ls if m]
        if marks and not ls[0][2]:  # はじめの行は全体のテーマで、番号のついた行が項目
            top = marks[0]
    if top:
        out = [t for m, t, _ in ls if m == top]
        one = [s for s in lines if mark(s)[0] == top and re.match(r'\(?1\D', s)]
        if len(one) > 1 and ls[0][2]:  # 小さな項目も(1)(2)と書いてあるときは、答える人のある行だけ
            out = [t for m, t, a in ls if m == top and a]
    else:
        out = [t for k, (m, t, a) in enumerate(ls) if not m and (a or k == 0)]
    return [x for x in (re.sub(r'\s*【[^】]*】?\s*', '', t).strip() for t in out) if x]


# 公式ページの書きまちがいと、質問しなかった人
SKIP = {('2023-06-23', '平井 伸治'),  # 知事の名前が、質問した議員の所に書いてある。だれの質問か分からない
        ('2024-06-27', '内田 隆嗣')}  # 欠席と書いてある


def questions(ms):
    ids = {c.key(m['name']): m for m in ms}
    out = []
    for blk in re.findall(r'(?s)◆(.*?)(?=◆|次のページ)', pane(c.get(S, SESS)[0])):
        y = re.search(r'(令和|平成)(\d+)', c.text(blk))
        if not y or y[1] != '令和' or int(y[2]) < 5:
            continue
        for h, t in c.links(blk, B):
            if '定例会' not in t or (y[2], t[:2]) == ('5', '2月'):
                continue
            for u in dict.fromkeys(u for u, z in c.links(c.get(S, h)[0], h) if z in ('代表質問', '一般質問・質疑')):
                for v, z in c.links(c.get(S, u)[0], u):
                    d = re.search(r'対する(代表質問|一般質問).*?(\d+)月(\d+)日', z)
                    if not d:
                        continue
                    date = f'{int(y[2]) + 2018}-{int(d[2]):02d}-{int(d[3]):02d}'
                    for who, body in re.findall(r'(?s)<h2 class="Title">(.*?)</h2>(.*?)(?=<h2 class="Title">|$)', pane(c.get(S, v)[0])):
                        w = flat(who)
                        p = re.fullmatch(r'(.+?) ?\((.+?)\)', w)
                        if p:
                            n, g = p[1], p[2]
                        else:
                            p = re.fullmatch(r'(鳥取県議会自由民主党|鳥取県議会民主とっとり|会派民主) ?(.+)', w)
                            if not p:
                                print('とばした見出し', date, w)
                                continue
                            g, n = p[1], p[2]
                        if (date, n) in SKIP:
                            continue
                        lines = [x for x in (flat(s) for s in re.split(SPLIT, body.split('class="PageControl"')[0])) if x and not x.startswith('<')]
                        m = ids.get(c.key(n))
                        out.append(dict(date=date, kind=d[1], name=m['name'] if m else n, group=g, items=titles(lines) if lines else [], url=v, member=m['id'] if m else ''))
                        if '-v' in sys.argv:
                            print('@', date, d[1], n, g, m and m['id'], *lines, '=>', out[-1]['items'], sep='\n   ')
    return out


if __name__ == '__main__':
    seats, ms = members()
    qs = questions(ms)
    ds = sorted(q['date'] for q in qs)
    f = lambda d: f'{d[:4]}年{int(d[5:7])}月'
    c.save(S, seats, ms, qs, dict(
        list=LIST, zone=LIST, asof=TODAY, unit='期', ex='鳥取市', span=f'{f(ds[0])}から{f(ds[-1])}まで',
        how='鳥取県議会の公式サイトにある、定例会ごとの「代表質問」と「一般質問・質疑」のページから、大きな項目の題名を集めました。質問する前に出された項目なので、当日の質問とは少しちがうことがあります。',
        limit=''))
