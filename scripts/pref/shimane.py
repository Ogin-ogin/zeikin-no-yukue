"""島根県議会の公式ページから data/giin/shimane.json を作る。使い方: python -X utf8 scripts/pref/shimane.py
質問項目のPDFには会派がのっていないので、questions の group は空にする。
質問項目のPDFは、名前と項目が別の列にあるので、字の位置まで分かる pypdfium2 で読む。"""
import os, re, sys, unicodedata
import common as c
sys.path.extend(filter(None, [os.environ.get('PDFPY')]))

S = 'shimane'
G = 'https://www.pref.shimane.lg.jp/gikai/'
LIST, ZONE, TEISU = G + 'gaido/meibo/', G + 'gaido/meibo/tiku.html', G + 'gaido/teisu.html'
KAKO, SAIKIN = G + 'ugoki/gikai_kako/', G + 'ugoki/saikin/'
TODAY = '2026-12-28'
SEI = {'五百川': 3, '多々納': 3, '角': 1, '原': 1, '岸': 1}  # 名字の字数。ほかは2字(よみの切れ目と合うことを確かめた)
IMAGE = {'giin05_sumi': ('角智子', 'すみ ともこ'), 'giin20_itohara': ('絲原德康', 'いとはら とくやす')}  # ページでは名前が画像。議員名別名簿(PDF)から

TIME = re.compile(r'\( ?(\d+ ?分|:? ?[知関教警])')  # 「( 30分 : 知事、教育長 )」の行


def body(url):
    b = re.sub(r'(?s)<!--.*?-->', '', c.get(S, url)[0])
    return b[b.index('id="page-content"'):b.index('id="content-purpose-left"')]


def split(n):
    for k, v in SEI.items():
        if n.startswith(k) and (v > 1 or len(n) <= 3):
            return f'{n[:v]} {n[v:]}'
    return f'{n[:2]} {n[2:]}'


def members():
    seats = {}
    for r in c.rows(body(TEISU)):
        r = [c.text(x) for x in r]
        if len(r) == 3 and r[0].endswith('選挙区') and r[2].endswith('人'):
            seats[r[0][:-3]] = int(r[2][:-1])
    pages = [u for u, t in c.links(body(ZONE), ZONE) if u.startswith(LIST) and u != LIST]
    out = []
    for z in pages:
        for u in dict.fromkeys(u for u, _ in c.links(body(z), z) if '/simeibetu/' in u):
            i = u.rsplit('/', 1)[1][:-5]
            b = body(u)
            f, last = {}, None
            for tr in re.findall(r'(?s)<tr\b[^>]*>(.*?)</tr>', b):
                th = [x for x in (c.text(x) for x in re.findall(r'(?s)<th\b[^>]*>(.*?)</th>', tr)) if x]
                last = th[-1] if th else last
                f.setdefault(last, []).extend(re.findall(r'(?s)<td\b[^>]*>(.*?)</td>', tr))
            if i in IMAGE:
                name, kana = IMAGE[i]
            else:
                x = re.sub(r'(?s)<span style="letter-spacing:[^"]*">\s*(\S)</span>', r'\1|', f['氏名'][0])
                name, kana = re.fullmatch(r'(.+?)\((.+?)\)', c.text(re.sub(r'<[^>]+>', '', x)).replace(' ', '')).groups()
                kana = kana.replace('|', ' ')
            posts = [re.sub('[【】]', '', c.text(x)) for x in f['所属委員会']]
            out.append(dict(id=i, name=split(name), kana=kana, group=c.text(f['所属会派'][0]).replace('会派に属しない', '会派に属しない議員'),
                            district=c.text(f['選挙区'][0])[:-3], terms=int(re.match(r'(\d+)回', c.text(f['当選回数'][0]))[1]),
                            posts=[p for p in posts if re.search('委員会$|議長$', p)], url=u))
    return seats, out


def rects(url):
    """PDFの字のかたまり。(ページ, 上下のまん中, 左はし, 文字) を上から順に。"""
    import pypdfium2
    out = []
    for k, pg in enumerate(pypdfium2.PdfDocument(c.raw(S, url)[0])):
        tp = pg.get_textpage()
        for i in range(tp.count_rects()):
            l, b, r, t = tp.get_rect(i)
            s = unicodedata.normalize('NFKC', tp.get_text_bounded(l, b, r, t)).strip()
            if s and s not in '.:':
                out.append((k, (b + t) / 2, l, s))
    return sorted(out, key=lambda x: (x[0], -x[1]))


def rows(rs, gap=6.5):
    """同じ高さのかたまりを、左から順につないで1行にする。(高さ, 左はし, 文字, かたまり)"""
    out, row = [], []
    for x in rs + [(-1, 0, 0, '')]:
        if row and (x[0] != row[0][0] or row[0][1] - x[1] > gap):
            r = sorted(row, key=lambda z: z[2])
            out.append((row[0][1], r[0][2], re.sub(r'\s+', ' ', ''.join(z[3] for z in r)), r))
            row = []
        row.append(x)
    return out


def items(rs):
    """番号のいちばん近くにある字を、その番号の題名にする(2行に折り返した題名も読めるように)。"""
    col = min((l for _, _, l, s in rs if re.match(r'\d', s)), default=0)
    nums, txt = [], []
    for y, _, _, r in rows(rs):
        n = ''
        while r and r[0][2] < col + 12 and re.fullmatch(r'\d+ ?\.?', r[0][3]):
            n += r[0][3].strip(' .')
            r = r[1:]
        m = re.match(r'(\d+) ?\. ?(.+)', r[0][3]) if r and not n and r[0][2] < col + 5 else None
        if m:
            n, r = m[1], [(*r[0][:3], m[2])] + r[1:]
        if n:
            nums.append((y, int(n)))
        if r:
            txt.append((y, ''.join(z[3] for z in r)))
    txt = [(y, s) for y, s in txt if nums and y < nums[0][0] + 10]  # 答える人の行の折り返しは、のぞく
    # 番号ごとに、いちばん近い行がその題名。あまった行は、上の題名が終わっていなければそのつづき、終わっていれば下の題名の前半
    own = {min(range(len(txt)), key=lambda k: abs(txt[k][0] - y)): n for y, n in nums}
    out, hold = {n: '' for _, n in nums}, ''
    for k, (_, s) in enumerate(txt):
        if k in own:
            n = own[k]
            out[n], hold = hold + s, ''
        elif not own.keys() & set(range(k)) or re.search(r'について\.?$', out[n]):
            hold += s
        else:
            out[n] += s
    if hold:
        out[n] += hold
    if list(out) != list(range(1, len(out) + 1)) or not all(out.values()):
        sys.exit(f'項目が読めない {out}')
    return [re.sub(r'(^|(?<=について))\. ?|\s*\.$', '', x) for x in out.values()]


def block(date, kind, u, rs, ids, out):
    rw, cur, body = rows(rs), None, []

    def close():
        if cur:
            cur['items'] = items(body)
            out.append(cur)
    prev = ''
    for i, (_, _, x, r) in enumerate(rw):
        nxt = rw[i + 1][2] if i + 1 < len(rw) else ''
        if TIME.match(x):
            n = prev.replace(' ', '')
            m = ids.get(c.key(n))
            cur, body = dict(date=date, kind='代表質問' if kind == '代表質問' else '一般質問', name=m['name'] if m else split(n),
                             group='', items=[], url=u, member=m['id'] if m else ''), []
        elif TIME.match(nxt) or '《休憩' in x.replace(' ', '') or x.startswith('※'):
            close()  # つぎの人の名前
            cur, prev = None, x
        elif cur:
            body += r
    close()


def questions(ms):
    ids = {c.key(m['name']): m for m in ms}
    sess = [u for u, t in c.links(body(KAKO), KAKO) if re.search(r'令和[5-9]年\d+月定例会', t) and '/r0502/' not in u]
    sess += [u for u, t in c.links(body(SAIKIN), SAIKIN) if '定例会' in t and u != SAIKIN]
    out = []
    for s in dict.fromkeys(sess):
        y = 2018 + int(re.search(r'/r(\d\d)\d\d/', s)[1])
        for u, t in c.links(body(s), s):
            d = re.search(r'【(代表質問|一般質問|一問一答)】\s*(\d+)月(\d+)日', t)
            if not d:
                continue
            date, rs = f'{y}-{int(d[2]):02d}-{int(d[3]):02d}', rects(u)
            for page in sorted({x[0] for x in rs}):
                block(date, d[1], u, [x for x in rs if x[0] == page], ids, out)
    # 2023年6月23日の池田一議員は、6月20日の質問のつづき(同じ項目の紙)なので、1回に数える
    return [q for q in out if (q['date'], q['name']) != ('2023-06-23', '池田 一')]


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
        list=LIST, zone=ZONE, asof=TODAY, unit='回', ex='松江', span=f'{f(ds[0])}から{f(ds[-1])}まで',
        how='島根県議会の公式サイトにある、定例会ごとの「質問項目」(PDF)から、題名を集めました。一問一答の質問は、一般質問に入れています。質問する前に出された項目なので、当日の質問とは少しちがうことがあります。',
        limit=''))
