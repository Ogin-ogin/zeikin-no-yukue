"""福島県議会。使い方: python -X utf8 scripts/pref/fukushima.py"""
import io, re
import common as c
from kita import *

S, W = 'fukushima', 'https://www.pref.fukushima.lg.jp/site/gikai/'
LIST = W + 'gensyokugiinmeibo-aiueo2015.html'
# 公式の名簿は姓と名を続けて書いているので、切れ目だけをここで決める(字とよみは公式のまま)
SEI = dict(x.split(':') for x in '''赤津:あかつ 安部:あべ 荒:あら 石井:いしい 伊藤:いとう 猪俣:いのまた 今井:いまい 瓜生:うりう 江花:えばな 太田:おおた 大橋:おおはし 大場:おおば
金澤:かなざわ 神山:かみやま 亀岡:かめおか 川前:かわまえ 木村:きむら 佐久間:さくま 佐々木:ささき 佐藤:さとう 三瓶:さんぺ 鈴木:すずき 先崎:せんざき 髙野:たかの 高宮:たかみや 鳥居:とりい
長尾:ながお 橋本:はしもと 半沢:はんざわ 古市:ふるいち 誉田:ほんだ 真山:まやま 水野:みずの 満山:みつやま 三村:みむら 宮川:みやかわ 宮下:みやした 宮本:みやもと 安田:やすだ 矢吹:やぶき
山内:やまうち 山口:やまぐち 山田:やまだ 吉田:よした 渡辺:わたなべ 渡邊:わたなべ 渡部:わたなべ'''.split())
KAIHA = {'自由民主党': '自由民主党福島県議会議員会', '県民連合': '福島県議会県民連合議員会', '日本共産党': '日本共産党福島県議会議員団', '公明党': '公明党福島県議会議員団', '日本維新・無所属の会': '日本維新・無所属の会'}


def split(name, kana):
    n = max((k for k in SEI if name.startswith(k)), key=len)
    want(kana.startswith(SEI[n]), (name, kana))
    return n + ' ' + name[len(n):], SEI[n] + ' ' + kana[len(SEI[n]):]


def roster():
    b, u = c.get(S, W + 'senkyokuzu2011.html')
    t = c.text(b)
    seats = {d: int(n) for d, n in re.findall(r'(\S+[市郡町村])\s+(\d+)人', t[t.index('選挙区数'):t.index('選挙区図 [')])}
    want(len(seats) == 19 and sum(seats.values()) == 58, seats)
    dist = {d.replace('・', ''): d for d in seats}
    b, u = c.get(S, W + 'meibo-kaiha201712.html')
    t = c.text(b)
    num = {k: int(re.search(re.escape(v) + r'\s*\((\d+)名\)', t)[1]) for k, v in KAIHA.items()}
    posts = {}
    for p, pat in (('jyouninniinnkai20171101', r'(?s)<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|<h2|$)'), ('meibo-tyousatokubetu201712', r'(?s)<(?:h2|caption)[^>]*>((?:(?!</h2>|</caption>).)*?委員会.*?)</(?:h2|caption)>(.*?)(?=<h2|$)')):
        b, _ = c.get(S, f'{W}{p}.html')
        for h, body in re.findall(pat, b):
            h = re.sub(r'\s*定数.*|\s', '', c.text(h).replace('定数', ' 定数'))
            for r in c.rows(body):
                x = [c.text(y) for y in r]
                if len(x) == 6 and re.search('委員|理事', x[0]):
                    posts.setdefault(c.key(x[1]), []).append(h + ('' if x[0] == '委員' else f'({x[0]})'))
    b, u = c.get(S, LIST)
    ms = []
    for r in c.rows(b):
        i = next((i for i, x in enumerate(r) if len(r) - i == 5 and c.text(r[i]).startswith(tuple(SEI))), None)
        if i is None:
            continue
        name, kana, d, n, g = (c.text(x) for x in r[i:])
        (l, _), = c.links(r[i], u)
        name, kana = split(name, kana)
        ms.append(member(re.sub(r'^syoukai-|\d+$', '', l.rsplit('/', 1)[1][:-5]), name, kana, KAIHA[g], dist[d.replace('・', '')], int(n), posts.pop(c.key(name), []), l))
    want(all(sum(m['group'] == v for m in ms) == num[k] for k, v in KAIHA.items()), num)
    want(not posts, posts)
    return seats, ms


KAN = {k: i for i, k in enumerate('一 二 三 四 五 六 七 八 九 十 十一 十二 十三 十四 十五 十六 十七 十八 十九 二十 二十一 二十二 二十三 二十四 二十五'.split(), 1)}


def titles(url):
    """質問要旨のPDFから「一 県政運営について」のような大きな題名だけを読む。(題名の一覧, 最初の行の文字)"""
    import pdfplumber
    it, first, on = [], '', False
    b, _ = c.raw(S, url)
    if not b.startswith(b'%PDF'):
        return [], ''
    with pdfplumber.open(io.BytesIO(b)) as p:
        for g in p.pages:
            first = first or sq((g.extract_text() or '')[:120])
            t = max(g.find_tables(), key=lambda t: t.bbox[3] - t.bbox[1], default=None)
            if not t:
                continue
            x = min(k[2] for k in t.cells if k[0] < t.bbox[0] + 5)  # 1列めの右はし
            last = None
            for w in g.filter(lambda o: o['object_type'] != 'char' or o['x0'] < x - 1).extract_text_lines():
                s, gap = sq(w['text']), w['top'] - last if last else 99
                last = w['top']
                m = re.match(r'([一二三四五六七八九十]+)\s*(\S.*)', s)
                if m and w['x0'] < t.bbox[0] + 12 and KAN.get(m[1]) == len(it) + 1:
                    it.append(m[2])
                    on = True
                elif on and gap < 22 and not re.search('について$', it[-1]) and not re.match(r'\d', s):
                    it[-1] = glue(it[-1], s)
                else:
                    on = False
    return it, first


def questions():
    qs = []
    b, u = c.get(S, W + 'teireikaitoukekka-top.html')
    ses = [(m[1], l) for l, _ in c.links(b, u) if (m := re.search(r'/(20\d{4})kekka\.html$', l)) and m[1] >= '202306']
    b, u = c.get(S, W + 'teireikai-nittei-itiran.html')
    ses += [(m[1], l) for l, _ in c.links(b, u) if (m := re.search(r'/(20\d{4})nittei\.html$', l)) and m[1] > max(s for s, _ in ses)]
    for ym, l in sorted(dict(ses).items(), reverse=True):
        b, u = c.get(S, l)
        n0, d, kind = len(qs), None, None
        flat = re.sub(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', lambda m: f' [[{m[1]}|{c.text(m[2])}]] ', re.sub(r'(?s)<!--.*?-->|<script.*?</script>', '', b))
        for m in re.finditer(r'(代表質問|一般質問|\((?:代表|一般)\)|総括審査会)|(\d+)月(\d+)日|\[\[([^|\]]+\.pdf)\|([^\]]*?)\]\]', c.text(flat)):
            if m[1]:
                kind = '代表質問' if '代表' in m[1] else '一般質問' if '一般' in m[1] else None
            elif m[2]:
                d = date(ym[:4], m[2], m[3])
            else:
                x = re.match(r'(?:質問要旨:)?\s*([^\s()]{2,8}?)\s*(?:議員)?\s*\((.+?)\)', m[5])
                if not x or not kind or '順序' in m[5]:
                    continue
                url = c.urllib.parse.urljoin(u, m[4])
                it, first = titles(url)
                k = re.search(r'質問\s*\(\s*(?:追\s*加\s*)?(代\s*表|一\s*般)', first)
                e = re.search(r'\(\s*(\d+)\s*月\s*(\d+)\s*日', first)
                if not it:
                    print('  題名が読めない', ym, x[1], url, first[:40])
                    continue
                want(k and re.sub(r'\s', '', k[1]) in kind, (ym, x[1], kind, first))
                if e and date(ym[:4], e[1], e[2]) != d:
                    print('  日付がちがう', ym, x[1], d, first)
                qs.append(question(d, kind, x[1], x[2], [i for i in it if i != 'その他'], url))
        print(ym, len(qs) - n0, sorted({(q['date'][5:], q['kind'][:2]) for q in qs[n0:]}))
    return qs


if __name__ == '__main__':
    seats, ms = roster()
    finish(S, seats, ms, questions(), list=LIST, zone=W + 'meibo-senkyoku.html', unit='期', ex='福島市',
           how='福島県議会のホームページにある、議員ごとの「質問要旨」のPDFから、大きな題名だけを、そのまま集めました。', limit='')
