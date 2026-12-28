"""北海道・東北の7つの議会(hokkaido, aomori, iwate, miyagi, akita, yamagata, fukushima)で使う部品。"""
import re, unicodedata
from common import key, text

nk = lambda s: unicodedata.normalize('NFKC', s)
sq = lambda s: re.sub(r'\s+', ' ', re.sub('[\U000e0100-\U000e01ef\u200b\ufeff\ufe00-\ufe0f]', '', nk(s))).strip()

_K = 'あa いi うu えe おo かka きki くku けke こko さsa しshi すsu せse そso たta ちchi つtsu てte とto なna にni ぬnu ねne のno はha ひhi ふfu へhe ほho まma みmi むmu めme もmo やya ゆyu よyo らra りri るru れre ろro わwa をo んn がga ぎgi ぐgu げge ごgo ざza じji ずzu ぜze ぞzo だda ぢji づzu でde どdo ばba びbi ぶbu べbe ぼbo ぱpa ぴpi ぷpu ぺpe ぽpo'
_K = {x[0]: x[1:] for x in _K.split()}


def romaji(kana):
    """よみ → id に使う半角英数字("さとう まさき" → "satou-masaki")。議員ごとのページがない議会だけで使う。"""
    s, out = kana.replace(' ', '-'), ''
    for i, c in enumerate(s):
        if c in 'ゃゅょ' and out:
            out = re.sub('i$', '', out)
            out += ('' if re.search('(sh|ch|j)$', out) else 'y') + {'ゃ': 'a', 'ゅ': 'u', 'ょ': 'o'}[c]
        elif c == 'っ':
            out += _K.get(s[i + 1:i + 2], ' ')[0]
        else:
            out += _K.get(c, c)
    return out


def date(year, month, day):
    return f'{int(year):04d}-{int(month):02d}-{int(day):02d}'


def reiwa(s):
    return 2018 + (1 if nk(s) == '元' else int(nk(s)))


def link(questions, members, alias={}):
    """質問した人を、いまの議員につなぐ。議員でなくなった人は ""。"""
    ix = {key(m['name']): m for m in members}
    for q in questions:
        k = key(q['name'])
        m = ix.get(alias.get(k, k))
        if m:
            q['member'], q['name'] = m['id'], m['name']
        elif q['name'].count(' ') > 1:  # 「柴 田 正 人」のような字の間のあき
            q['name'] = q['name'].replace(' ', '')
    return questions


def span(questions):
    if not questions:
        return ''
    a, b = min(q['date'] for q in questions), max(q['date'] for q in questions)
    return f'{int(a[:4])}年{int(a[5:7])}月から{int(b[:4])}年{int(b[5:7])}月まで'


def member(id, name, kana, group, district, terms, posts, url):
    return dict(id=id, name=sq(name), kana=sq(kana), group=sq(group), district=sq(district), terms=terms, posts=[sq(p) for p in posts if sq(p)], url=url)


def want(ok, msg):
    if not ok:
        raise SystemExit('合いません: ' + str(msg))


def lines(cell):
    """ますの中のHTML → 行の一覧。番号つきの箇条書き(ol)は番号をつける。"""
    def ol(m):
        n = [0]
        return re.sub(r'(?i)<li\b[^>]*>', lambda _: (n.__setitem__(0, n[0] + 1), f'<br>{n[0]}. ')[1], m[1])
    cell = re.sub(r'(?is)<ol\b[^>]*>((?:(?!<ol\b).)*?)</ol>', ol, cell)
    return [x for x in (sq(text(y)) for y in re.split(r'(?i)<br\s*/?>|</?p\b[^>]*>|</?li\b[^>]*>|</?div\b[^>]*>|</?ul\b[^>]*>|</?ol\b[^>]*>', cell)) if x]


def outline(ls):
    """質問の項目の行 → ['題名', '題名 1．小見出し 2．小見出し', ...]。
    大きな番号は「前の番号+1」のときだけ番号とみなす(「2040年問題」などを番号とまちがえないため)。番号のない行は、番号つきの一覧なら前の行の続き、
    番号のない一覧なら1つの題名。ア・イや①の細かい見出しは入れない。「その他」だけの項目は入れない。"""
    ls = [x for x in (sq(x) for x in ls) if x]
    numbered = any(re.match(r'1\s*(?:[.,、:]|\s|(?=[^\d\s年月日]))', x) for x in ls[:2])
    it, n, sub, skip = [], 0, 0, False
    for x in ls:
        m = re.match(rf'{n + 1}\s*(?:[.,、:]\s*|\s+|(?=\D))(?=\S)', x) if numbered else None
        s = re.match(r'[(](\d{1,2})[)]\s*', x)
        if m:
            it.append([x[m.end():], []])
            n, sub, skip = n + 1, 0, False
        elif s and it:
            it[-1][1].append(x[s.end():])
            skip = False
        elif it and re.match(r'(?:[アイウエオカキクケコサシ]|[a-z])(?:[\s.)、:]|$)|<\d+>|[(][アイウエオカキクケコa-z][)]', x):
            skip = True
        elif skip:
            pass
        elif not numbered or not it:
            it.append([x, []])
        elif it[-1][1]:
            it[-1][1][-1] = glue(it[-1][1][-1], x)
        else:
            it[-1][0] = glue(it[-1][0], x)
    out = []
    for t, subs in it:
        if re.fullmatch(r'その他[。.]?', t) and not subs:
            continue
        cur, k = t, 0
        for i, s in enumerate(subs, 1):
            if len(cur) + len(s) > 190 and cur != t:  # 小見出しが多い題名は、同じ題名をつけて2つ以上に分ける
                out.append(cur)
                cur = t
            cur += f' {i}．{s}'
        out.append(cur)
    return out


def glue(a, b):
    """途中で改行された題名をつなぐ。英数字どうしのときだけ空白を入れる。"""
    return a + (' ' if re.search(r'[A-Za-z0-9]$', a) and re.match(r'[A-Za-z0-9]', b) else '') + b


def tables(slug, url):
    """PDFの表。[(表の上に書いてある文字, [行ごとのますの文字(改行つき)])] の一覧。罫線で読むので pdfplumber を使う。"""
    import io
    import pdfplumber
    from common import raw
    out = []
    with pdfplumber.open(io.BytesIO(raw(slug, url)[0])) as p:
        for g in p.pages:
            top = g.bbox[1]
            for t in sorted(g.find_tables(), key=lambda t: t.bbox[1]):
                head = g.crop((g.bbox[0], top, g.bbox[2], max(t.bbox[1], top + 1))).extract_text() or ''
                out.append((sq(head), [[circle(x or '') for x in r] for r in t.extract()]))
                top = min(t.bbox[3], g.bbox[3] - 2)
    return out


def circle(s):
    """①〜⑳ を <1>〜<20> にして(ただの数字とまざらないように)から、字の形をそろえる。"""
    return nk(re.sub('[①-⑳]', lambda m: f'<{ord(m[0]) - 0x245F}>', s))


def question(date, kind, name, group, items, url):
    return dict(date=date, kind=kind, name=sq(name), group=sq(group), items=items, url=url, member='')


def finish(slug, seats, ms, qs, alias={}, **meta):
    from common import save
    link(qs, ms, alias)
    was = sorted({q['name'] for q in qs if not q['member']})
    print('いまの議員でない人:', ' / '.join(was))
    save(slug, seats, ms, qs, dict(asof='2026-12-28', span=span(qs), **meta))
