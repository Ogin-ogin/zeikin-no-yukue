"""岡山県議会の公式ページから data/giin/okayama.json を作る。使い方: python -X utf8 scripts/pref/okayama.py
代表質問のPDFは表の中で題名が折り返しているので、字の位置まで分かる pypdfium2 で読む。"""
import ctypes, os, re, sys, unicodedata
import common as c
sys.path.extend(filter(None, [os.environ.get('PDFPY')]))

S = 'okayama'
B = 'https://www.pref.okayama.lg.jp/site/gikai/'
LIST, ZONE, TEISU, SESS = B + '03-04.html', B + '03-01.html', B + '556455.html', B + '09-02.html'
TODAY = '2026-12-28'


def body(url):
    b = re.sub(r'(?s)<!--.*?-->', '', c.get(S, url)[0]).replace('\u200b', '')
    return b[b.index('id="main_body"'):b.index('class="pankuzu_bottom"')]


def members():
    seats = {}
    tab = [[c.text(x) for x in r] for r in c.rows(body(TEISU))]
    for k in (0, 2, 4):  # 表は、左の列から下へ順にならんでいる
        for r in tab:
            if len(r) > k + 1 and r[k + 1].isdigit():
                seats[r[k]] = int(r[k + 1])
    out = []
    first = body(B + '04-01.html')
    pages = [B + '04-01.html'] + [u for u, t in c.links(first, B) if re.search(r'/04-\d\d\.html$', u)]
    for u in dict.fromkeys(pages):
        b, p = body(u), re.search(r'(04-\d\d)\.html', u)[1]
        d = c.text(re.search(r'(?s)<h3[^>]*>(.*?)</h3>', b)[1])
        got = re.findall(r'(?s)<(?:p|td[^>]*)>\s*(?:<a id="(\d+)">)?\s*([^<>]+?[（(][^<>()（）]+[）)])\s*(?:</a>)?\s*(?:</p>)?\s*<ol[^>]*>(.*?)</ol>', b)
        for k, (i, t, ol) in enumerate(got, 1):  # ページ内の番号(i)は、ない人や重なる人がいるので、id には並び順を使う
            n = re.fullmatch(r'(.+?) ?\((.+?)\)', c.text(t))
            f = [c.text(x) for x in re.findall(r'(?s)<li[^>]*>(.*?)</li>', ol)][:5]  # 6(生年月日)と7(住所)は読まない
            role = [x for x in f[3].split('、') if x not in ('-', '−', '—', 'ー', '')]
            com = [x for x in f[4].split('、') if x not in ('-', '−', '—', 'ー', '')]
            chair = {re.sub('(副?委員長)$', '', x): x for x in role if x.endswith('委員長')}
            posts = [x for x in role if not x.endswith('委員長')] + [x + (f"({chair.pop(x)[len(x):]})" if x in chair else '') for x in com] + list(chair.values())
            out.append(dict(id=f'{p}-{k}', name=n[1].strip(), kana=n[2].strip(), group=f[0], district=d,
                            terms=int(re.match(r'(\d+)期', f[1])[1]), posts=posts, url=f'{u}#{i}' if i and [x[0] for x in got].count(i) == 1 else u))
    return seats, out


def chars(url):
    """字ごとに (ページ, 字の下の線の高さ, 左, 字)。"""
    import pypdfium2
    import pypdfium2.raw as raw
    out = []
    for k, pg in enumerate(pypdfium2.PdfDocument(c.raw(S, url)[0])):
        tp = pg.get_textpage()
        for i in range(tp.count_chars()):
            s = tp.get_text_range(i, 1).strip()
            x, y = ctypes.c_double(), ctypes.c_double()
            if s and raw.FPDFText_GetCharOrigin(tp, i, x, y):
                out.append((k, y.value, x.value, s))
    return out


def lines(cs, lo, hi):
    """左はしが lo〜hi の字を、上の行から順につないで返す。"""
    out, row = [], []
    for x in sorted((x for x in cs if lo <= x[2] < hi), key=lambda x: -x[1]) + [(0, -99, 0, '')]:
        if row and row[0][1] - x[1] > 3:
            out.append((row[0][1], min(z[2] for z in row), unicodedata.normalize('NFKC', ''.join(z[3] for z in sorted(row, key=lambda z: z[2])))))
            row = []
        row.append(x)
    return out


def daihyo(url):
    """代表質問。(名前, 題名の一覧) の一覧。"""
    out, cs = [], chars(url)
    for k in sorted({x[0] for x in cs}):
        pg = [x for x in cs if x[0] == k]
        # 名前は、左はしに順位の数字がある行の、「氏名」の列にある
        name = [n for y, _, d in lines(pg, 0, 84) if d.isdigit() for z, _, n in lines(pg, 192, 260) if abs(z - y) < 3]
        if name:
            out.append((name[0], []))
        it, on = out[-1][1], False
        rows = [x for x in lines(pg, 260, 466) if not re.search('氏名|質問要旨|代表質問者|定例会$', x[2])]
        left = min(x for _, x, _ in rows)
        for _, x, s in rows:
            no = str(len(it) + 1)
            if x < left + 5 and s.startswith(no):  # 番号は左はしにある
                it.append(s[len(no):])
                on = True
            elif re.match(r'\(\d+\)', s):
                on = False
            elif on and it:
                it[-1] += s
    return out


def ippan(url):
    """一般質問。はじめの表にある名前の順に、うしろの「1 〇〇について [答える人]」のページを結びつける。"""
    t = c.pdf_text(S, url)
    head = re.split(r'一\s*般\s*質\s*問\s*予\s*定\s*者', t)[0]
    names = []
    for ln in head.split('\n'):
        m = re.match(r'(?:.*\D)?(\d{1,2}) +([^\d\[\]()・]+?) *$', ln)
        if m and 3 <= len(m[2].replace(' ', '')) <= 7 and not re.search('質問|について|番号|部長|知事|定例', m[2].replace(' ', '')):
            names.append(m[2].replace(' ', ''))
    out = []
    for b in re.split(r'\n(?=[ \u3000]*一\s*般\s*質\s*問\s+\S)', t)[1:]:
        h = re.match(r'\s*一\s*般\s*質\s*問(.*?)議\s*員', b.split('\n')[0])
        if not h:
            continue
        it, on = [], False
        for ln in b.split('\n')[1:]:
            ln = re.sub(r'\s+', ' ', ln).strip()
            z = re.sub(r'\s*\[[^\]]*\]?\s*$', '', ln).strip()  # 答える人をのぞく
            m = re.match(r'(\d{1,2}) *(\D.*|\d.*)', z)
            if m and int(m[1]) == len(it) + 1:
                it.append(m[2])
                on = True
            elif re.match(r'\(\d+\)|[ア-ン] |一括質問|一問一答|分割質問', ln):
                on = False
            elif on and z and not it[-1].endswith('について'):
                it[-1] += z  # 折り返した題名のつづき
        out.append((h[1].replace(' ', ''), it))
    return names, out


def questions(ms):
    ids = {c.key(m['name']): m for m in ms}
    out = []
    for u, t in c.links(body(SESS), SESS):
        if '定例会の日程' not in t:
            continue
        b = body(u)
        y, mo = map(int, re.search(r'令和(\d+)年(\d+)月定例会', c.text(b).replace(' ', '')).groups())
        if (y, mo) < (5, 5):
            continue
        for v, z in c.links(b, u):
            d = re.search(r'(\d+)月(\d+)日の(代表質問|一般質問)', z)
            if not d:
                continue
            date = f'{y + 2018}-{int(d[1]):02d}-{int(d[2]):02d}'
            if d[3] == '代表質問':
                got = daihyo(v)
            else:
                names, det = ippan(v)
                if len(names) != len(det) or any(not n.startswith(re.sub('^(自民党|民主・県民|民主県民|公明党|共産党|無所属).*?(?=.)', '', w)[:1]) for n, (w, _) in zip(names, det)):
                    print('要確認', date, names, [w for w, _ in det], v)
                got = [(n, i) for n, (_, i) in zip(names, det)]
            for n, it in got:
                m = ids.get(c.key(n))
                out.append(dict(date=date, kind=d[3], name=m['name'] if m else n, group=m['group'] if m else '', items=it, url=v, member=m['id'] if m else ''))
    return out


if __name__ == '__main__':
    seats, ms = members()
    qs = questions(ms)
    if '-v' in sys.argv:
        for m in ms:
            print(m)
        for q in qs:
            print(q['date'], q['kind'], q['name'], q['member'], q['items'])
    ds = sorted(q['date'] for q in qs)
    f = lambda d: f'{d[:4]}年{int(d[5:7])}月'
    c.save(S, seats, ms, qs, dict(
        list=LIST, zone=ZONE, asof=TODAY, unit='期', ex='岡山市中区', span=f'{f(ds[0])}から{f(ds[-1])}まで',
        how='岡山県議会の公式サイトにある、定例会ごとの「代表質問」「一般質問」の要旨(PDF)から、大きな項目の題名を集めました。質問する前に出された項目なので、当日の質問とは少しちがうことがあります。',
        limit=''))
