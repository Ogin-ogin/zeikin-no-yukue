"""茨城・栃木・群馬・埼玉・千葉・新潟で使う、質問の項目を読むための部品。"""
from html.parser import HTMLParser
from common import *
from common import key as _key, text as _text


def key(name):
    return _key(name).replace('緖', '緒')


def text(s):
    return _text(s).replace('\u200b', '').strip()


class _Lines(HTMLParser):
    """HTMLを (段, 文字) の行にする。<ol> の中は段が 1, 2, 3…、そうでない行は 0。"""
    BLOCK = {'p', 'div', 'br', 'li', 'ol', 'ul', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'tr', 'td', 'th', 'table', 'dd', 'dt'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.buf, self.ol, self.lv, self.new, self.skip = [], '', 0, 0, False, 0

    def flush(self):
        s = re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', self.buf).replace('\u200b', '')).strip()
        if s:
            self.out.append((self.lv if self.new else 0, s))
            self.new = False
        self.buf = ''

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'rt', 'rp'):
            self.skip += 1
        if tag in self.BLOCK:
            self.flush()
        if tag == 'ol':
            self.ol += 1
        if tag == 'li' and self.ol:
            self.lv, self.new = self.ol, True

    def handle_startendtag(self, tag, attrs):
        if tag in self.BLOCK:
            self.flush()

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'rt', 'rp') and self.skip:
            self.skip -= 1
        if tag in self.BLOCK:
            self.flush()
        if tag == 'ol' and self.ol:
            self.ol -= 1

    def handle_data(self, d):
        if not self.skip:
            self.buf += d


def lines(h):
    p = _Lines()
    p.feed(re.sub(r'(?s)<!--.*?-->', '', h))
    p.close()
    p.flush()
    return p.out


WHO = r'(?:[^()、,・\s]*知事|[^()、,・\s]*(?:長|管理者|委員|統括監|監|参事|理事|技監|補佐官))'


def clean(s):
    """題名のうしろの「(答弁者:○○)」「(知事、○○部長)」を取る。題名そのものは変えない。"""
    s = re.sub(r'\s*【資料】|\s*注意:氏名の一部にJIS規格.*$', '', s)
    s = re.sub(r'\s*\(答弁者?\s*[::][^()]*(?:\([^()]*\)[^()]*)*\)\s*$', '', s)
    return re.sub(rf'\s*\({WHO}(?:\s*[、,・]\s*{WHO})*\)\s*$', '', s).strip()


def outline(ls):
    """行の列 → ['題名 1．小見出し 2．小見出し', ...]。読めなかった行は (結果, 残り) の残りに入れる。"""
    top, left, last = [], [], None
    for lv, s in ls:
        m = re.match(r'(\d{1,2})\s*[.、:)]?\s*(.+)', s)
        sub = re.match(r'[((]\s*(\d{1,2})\s*[))]\s*(.*)', s) or re.match(r'([①-⑳])\s*(.*)', s)
        if lv == 1:
            top.append([s, []]); last = 't'
        elif lv == 2:
            top[-1][1].append(s); last = 's'
        elif lv > 2:
            last = 'x'
        elif sub and top:
            top[-1][1].append(sub[2]); last = 's'
        elif m and int(m[1]) == len(top) + 1:
            top.append([m[2], []]); last = 't'
        elif re.match(r'[ア-ン]\s*[ 、.)]|[ア-ン]\s|[a-z]\)|・', s) and top:
            last = 'x'
        elif top and last == 't':
            top[-1][0] += s
        elif top and last == 's':
            top[-1][1][-1] += s
        elif last != 'x':
            left.append(s)
    out = []
    for t, sub in top:
        t, sub = clean(t), [clean(x) for x in sub]
        if t in ('その他', 'その他について') and not sub or not t:
            continue
        s = t + ''.join(f' {i}．{x}' for i, x in enumerate((x for x in sub if x), 1))
        out.append(s if len(s) <= 200 else t)
    return out, left


def tie(ms, qs, alias={}):
    """質問した人を、いまの議員につなぐ。"""
    ix = {key(m['name']): m['id'] for m in ms}
    for q in qs:
        q['member'] = ix.get(key(alias.get(q['name'], q['name'])), '')
    return qs


def span(qs):
    a, b = min(q['date'] for q in qs), max(q['date'] for q in qs)
    return f'{a[:4]}年{int(a[5:7])}月から{b[:4]}年{int(b[5:7])}月まで'
