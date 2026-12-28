"""岐阜県議会の公式ページから data/giin/gifu.json を作る。使い方: python -X utf8 scripts/pref/gifu.py"""
import os, re, sys
from html.parser import HTMLParser
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
import parts_chubu as z
S = 'gifu'
B = 'https://www.pref.gifu.lg.jp/site/gikai'
LIST, ZONE = B + '/13309.html', B + '/13310.html'
# 公式の名簿は姓と名の間があいていないので、姓と読みで分ける(公式とちがえば止まる)
SEI = dict(x.split('=') for x in '''渡辺=わたなべ 水野=みずの 長屋=ながや 広瀬=ひろせ 澄川=すみかわ 中川=なかがわ 平野=ひらの 和田=わだ 辻井=つじい 藤本=ふじもと 伊藤=いとう 松岡=まつおか 恩田=おんだ 森=もり 黒田=くろだ
田中=たなか 猫田=ねこた 岩井=いわい 村下=むらした 木村=きむら 安井=やすい 国枝=くにえだ 所=ところ 尾藤=びとう 佐藤=さとう 酒向=さこう 牧田=まきた 小原=おはら 野島=のじま 長谷川=はせがわ 判治=はんじ
今井=いまい 平岩=ひらいわ 小川=おがわ 山内=やまうち 川上=かわかみ 高殿=たかどの 布俣=ぬのまた'''.split())
txt = lambda x: re.sub('[\U000e0100-\U000e01ef\u200b]', '', c.text(x))


def members():
    grp = {c.links(' '.join(r), LIST)[0][0]: txt(r[-1]) for r in c.rows(c.get(S, LIST)[0]) if c.links(' '.join(r), LIST)}
    b, u = c.get(S, ZONE)
    seats, ms, d = {}, [], ''
    for r in c.rows(b):
        if len(r) == 3:
            m = re.match(r'(.+?)\s*定数(\d+)', txt(r[0]))
            if not m:
                continue
            d = m[1]
            seats[d] = int(m[2])
        ln = c.links(' '.join(r), u)
        if not ln:
            continue
        url, n, k = ln[0][0], txt(r[-2]), txt(r[-1])
        s = next(s for s in sorted(SEI, key=len, reverse=True) if n.startswith(s) and k.startswith(SEI[s]))
        p = [[txt(x) for x in q] for q in c.rows(c.get(S, url)[0])]
        i = next(i for i, q in enumerate(p) if q[0].startswith('所属委員会'))
        end = next(j for j in range(i, len(p)) if p[j][0] == '住所')
        term = next(q[1] for q in p if q[0] == '当選回数')
        ms.append(dict(id=re.search(r'/(\d+)\.html', url)[1], name=f'{s} {n[len(s):]}', kana=f'{SEI[s]} {k[len(SEI[s]):]}', group=grp[url], district=d,
                       terms=int(re.search(r'\d+', term)[0]), posts=[q[-1] for q in p[i:end] if q[-1].replace('所属委員会等', '') and '委員会' in q[-1] or '議長' in q[-1] or '監査' in q[-1]], url=url))
    # 議長と副議長は、あいさつのページにだけ書いてある
    b, _ = c.get(S, B + '/56996.html')
    for post, n in re.findall(r'第\d+代(副?議長)\s*(\S+\s+\S+?)\s*\(', txt(b)):
        next(m for m in ms if c.key(m['name']) == c.key(n))['posts'].insert(0, post)
    return seats, ms


class Tree(HTMLParser):
    """入れ子の番号つき一覧(ol)の、1段目と2段目だけを読む。"""
    def __init__(self):
        super().__init__()
        self.depth, self.out = 0, []

    def handle_starttag(self, tag, attrs):
        if tag in ('ol', 'ul'):
            self.depth += 1
        elif tag == 'li' and self.depth == 1:
            self.out.append(['', []])
        elif tag == 'li' and self.depth == 2 and self.out:
            self.out[-1][1].append('')

    def handle_endtag(self, tag):
        if tag in ('ol', 'ul'):
            self.depth -= 1

    def handle_data(self, s):
        if self.depth == 1 and self.out:
            self.out[-1][0] += s
        elif self.depth == 2 and self.out and self.out[-1][1]:
            self.out[-1][1][-1] += s


def questions():
    qs = []
    for y in ('278196', '345638', '387416', '480578'):  # 令和5年〜8年の「本会議の情報」
        for url, t in c.links(*c.get(S, f'{B}/{y}.html')):
            if '質問の主な内容' not in t:
                continue
            p, _ = c.get(S, url)
            yr = z.year(re.search(r'令和\d+年第\d+回', c.text(p))[0])
            for tab in re.findall(r'(?is)<table.*?</table>', p):
                m = re.search(r'(\d+)月(\d+)日', c.text((re.search(r'(?is)<caption.*?</caption>', tab) or [''])[0]))
                if not m or z.day(yr, *m.groups()) < '2023-05':
                    continue
                blocks = []  # この日の人ごとの [質問, 題名の行, 行ごとの始まりの番号]
                for tr in re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>', tab):
                    r = re.findall(r'(?is)<td\b[^>]*>(.*?)</td>', tr)
                    ol = next((x for x in r if re.search(r'(?i)<ol', x)), '')
                    f = Tree()
                    f.feed(ol)
                    it = [[txt(a), [txt(x) for x in s if txt(x)]] for a, s in f.out if txt(a)]
                    st = int((re.search(r'(?i)<ol\b[^>]*start="(\d+)"', re.match(r'(?is).*?<ol\b[^>]*>', ol)[0]) or [0, 1])[1]) if ol else 0
                    if len(r) >= 4 and re.fullmatch(r'\d+', c.text(r[0])):
                        q = dict(date=z.day(yr, *m.groups()), kind='一般質問', name=re.sub(r'\s*\(.*', '', txt(r[2])), group='', url=url)
                        if not it:
                            # 公式の表には、題名が1行はやく(前の人の行の下に)入っている所がある。番号が1から始まる行なので、この人のものと分かる
                            (it, st) = blocks[-1][1].pop()
                            assert st == 1 and blocks[-1][1], (url, q['name'], it)
                        blocks.append([q, [(it, st)]])
                    elif it:
                        blocks[-1][1].append((it, st))
                for q, its in blocks:
                    n = 0
                    for it, st in its:
                        if st not in (1, n + 1):
                            print('番号がとんでいる', url, q['name'], n, st)
                        n += len(it)
                    tree = []
                    for x in [x for it, _ in its for x in it]:
                        if tree and x[0] == f'({tree[-1][0]})':  # 「(…について)」は、前の行の項目の続き
                            tree[-1][1] += x[1]
                        else:
                            tree.append(x)
                    qs.append(q | dict(items=z.fold(tree)))
    return qs


if __name__ == '__main__':
    seats, ms = members()
    qs = z.link(ms, questions())
    c.save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='期', ex='岐阜市', span='2023年6月から2026年12月まで',
           how='県議会のページにある、議会ごとの「質問の主な内容」(発言通告書記載事項一覧表)から、質問の題名を集めました。質問の前に出された予定なので、当日に変わったものがあるかもしれません。', limit=''))
