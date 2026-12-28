"""質問の題名の列を読む部品(静岡・三重・滋賀・京都・兵庫で使う)。

「1 題名」「(1) 小見出し」の並びを、['題名 1．小見出し 2．小見出し', ...] にする。言葉は変えない。"""
import html, re, unicodedata

MARU = {chr(0x2460 + i): f'\ue000{i + 1}\ue001' for i in range(20)}  # ①〜⑳。NFKCで数字にとけないようにする


def lines(b):
    """HTMLを、改行ごとの文字の列に。"""
    b = re.sub(r'(?is)<(script|style)\b.*?</\1>|<!--.*?-->|<rt>.*?</rt>', '', b)
    b = _ol(b)
    b = re.sub(r'(?i)<br\s*/?>|</?(?:p|div|li|ul|ol|tr|td|th|h\d|table|hr|dl|dt|dd)\b[^>]*>', '\x00', re.sub(r'[\r\n\t]+', ' ', b))
    out = []
    for x in html.unescape(re.sub(r'<[^>]+>', '', b)).split('\x00'):
        x = clean(x)
        if x:
            out.append(x)
    return out


def _ol(b):
    """<ol> の番号は文字になっていないので、「1 」「(1) 」を書きたす。"""
    st = []

    def f(m):
        t = m[0].lower()
        if re.match(r'<[ou]l', t):
            n = re.search(r'start\s*=\s*["\']?(\d+)', t)
            st.append([t[1], int(n[1]) - 1 if n else 0])
        elif t.startswith('</'):
            if st:
                st.pop()
        elif st and st[-1][0] == 'o':
            st[-1][1] += 1
            n = sum(x[0] == 'o' for x in st)
            return m[0] + (f'{st[-1][1]} ' if n == 1 else f'({st[-1][1]}) ')
        return m[0]
    return re.sub(r'(?i)</?[ou]l\b[^>]*>|<li\b[^>]*>', f, b)


def clean(x):
    x = re.sub('[\u200b\ufeff\ufe00-\ufe0f\U000e0100-\U000e01ef]', '', x)
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', ''.join(MARU.get(c, c) for c in x))).strip()


def items(ls, log=None):
    """題名の一覧。番号の下の(1)(2)は「1．」にしてつなぎ、その下の①やアは入れない。
    つなぐと長すぎるときは、大きな題名だけにする。log には番号のない行を入れる(目で見て確かめるため)。"""
    out, deep = [], False
    for x in ls:
        m = re.match(r'(\d{1,2})(?:\s*[.、,)]\s*|\s+|(?=[^\d\s年月日人%回つ期次]))(\S.*)', x)
        s = re.match(r'[(<\[]\s*(\d{1,2})\s*[)>\]]\s*(.*)', x)
        c = re.match('\ue000(\\d+)\ue001\\s*(.*)', x)
        k = re.match(r'[アイウエオカキクケコ][\s.)、]\s*(.+)|\([アイウエオカキクケコa-z]\)\s*(.+)', x)
        if m and int(m[1]) == len(out) + 1:
            out.append([m[2], []])
            deep = False
        elif s and out:
            out[-1][1].append(f'{s[1]}．{s[2]}')
            deep = True
        elif c and out:
            if not deep:
                out[-1][1].append(f'{c[1]}．{c[2]}')
        elif k and out:
            continue
        elif out:
            if log is not None:
                log.append((out[-1][0][:30], x))
            x = re.sub(r'^(?:o(?![a-z])|[○・])\s*', '', x)
            if out[-1][1]:
                if not deep or not re.match(r'[-~〜*※]', x):
                    out[-1][1][-1] += ' ' + x
            else:
                out[-1][0] += ' ' + x
        else:
            if log is not None:
                log.append(('(先頭)', x))
            out.append([x, []])
    r = []
    for a, b in out:
        t = re.sub('[\ue000\ue001]', '', ' '.join([a] + b)).strip()
        r.append(t if len(t) <= 200 else re.sub('[\ue000\ue001]', '', a).strip())
    return [x for x in r if x not in ('その他', 'その他について')] or r
