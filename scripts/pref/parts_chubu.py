"""北陸・甲信・岐阜の6県で使う、質問の題名を読むための部品。使い方は README.md。"""
import re
import common as c

lines = lambda x: [y for y in (c.text(z) for z in re.split(r'(?i)<br\s*/?>|</p>|</li>|</div>', x)) if y]


def join(a, b):
    """折り返しをつなぐ。英語の単語どうしのときだけ間をあける。"""
    return a + (' ' if re.search(r'[A-Za-z]$', a) and re.match(r'[A-Za-z]', b) else '') + b


def fold(tree):
    """[(題名, [小見出し])] → ['題名 1．小見出し 2．小見出し']。200字をこえるときは題名だけ。「その他」は題名ではないので入れない。"""
    out = []
    for t, sub in tree:
        t = re.sub(r'\s+', ' ', t).strip()
        if not t or re.fullmatch(r'その他(について)?[。.]?', t):
            continue
        full = ' '.join([t] + [f'{i}．{re.sub(r"[ ]+", " ", s).strip()}' for i, s in enumerate(sub, 1)])
        out.append(full if len(full) <= 200 else t)
    return out


def outline(ls, tight=False):
    """「1 題名」「(1) 小見出し」の行の並びを題名の一覧にする。番号のない行は前の行の続き。
    tight は、番号と題名の間があいていない資料(「2人口減への対応」)のとき。"""
    tree, n = [], 0
    for x in ls:
        m = re.match(r'(\d{1,2})\s*(?:[.,、:)]\s*|\s+|(?=[^\d\s年月日.,%億万人名周回度次期号]))(?=\S|$)', x)
        if tight and not m:
            m = re.match(r'\d{1,2}(?=\D)', x)
            m = m if m and int(m[0]) == n + 1 else None
        s = re.match(r'\((\d+)\)\s*', x)
        if m and int(re.match(r'\d+', x)[0]) == n + 1:
            n += 1
            tree.append([x[m.end():], []])
        elif s and tree and int(s[1]) == len(tree[-1][1]) + 1:
            tree[-1][1].append(x[s.end():])
        elif not tree:
            raise ValueError(f'番号のない行から始まる {ls[:3]}')
        elif tree[-1][1]:
            tree[-1][1][-1] = join(tree[-1][1][-1], x)
        else:
            tree[-1][0] = join(tree[-1][0], x)
    return fold(tree)


def link(ms, qs, alias={}):
    """質問した人を名簿につなぐ。いまの議員でなければ member は空。"""
    ix = {c.key(m['name']): m for m in ms}
    for q in qs:
        k = c.key(q['name'])
        m = ix.get(alias.get(k, k))
        q['member'] = m['id'] if m else ''
        q['name'] = m['name'] if m else re.sub(r'\s+', ' ', q['name']).strip()
    return qs


def year(s):
    m = re.search(r'令和(元|\d+)年', s)
    return 2018 + (1 if m[1] == '元' else int(m[1]))


day = lambda y, m, d: f'{y}-{int(m):02d}-{int(d):02d}'
