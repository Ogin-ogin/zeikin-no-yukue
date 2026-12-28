"""長野県議会の公式ページから data/giin/nagano.json を作る。使い方: python -X utf8 scripts/pref/nagano.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
import parts_chubu as z
S = 'nagano'
B = 'https://www.pref.nagano.lg.jp/gikai'
LIST, ZONE = B + '/gikai/giin/toha.html', B + '/gikai/giin/senkyoku/index.html'
# 公式のふりがなは姓と名の間があいていないので、姓の読みで分ける(読みが公式とちがえば止まる)
SEI = dict(x.split('=') for x in '''埋橋=うずはし 風間=かざま 勝山=かつやま 加藤=かとう 髙島=たかしま 西沢=にしざわ 服部=はっとり 望月=もちづき 山口=やまぐち 和田=わだ 青木=あおき 勝野=かつの
小林=こばやし 中川=なかがわ 萩原=はぎわら 百瀬=ももせ 両角=もろずみ 清水=しみず 林=はやし 師岡=もろおか 山田=やまだ 共田=ともだ 毛利=もうり 川上=かわかみ 小池=こいけ 竹村=たけむら 早川=はやかわ
宮下=みやした 堀内=ほりうち 山岸=やまぎし 酒井=さかい 向山=むかいやま 佐々木=ささき 丸山=まるやま 奥村=おくむら 宮本=みやもと 丸茂=まるも 続木=つづき 大井=おおい 小山=こやま 花岡=はなおか 藤岡=ふじおか
荒井=あらい 竹内=たけうち 佐藤=さとう 寺沢=てらさわ 依田=よだ 垣内=かきうち 大畑=おおはた 宮澤=みやざわ'''.split())


def members():
    grp = {}
    for t in re.findall(r'(?is)<table.*?</table>', c.get(S, LIST)[0]):
        m = re.match(r'(.+?)\s*\((\d+)人\)', c.text(t))
        if not m:
            continue
        ns = [c.key(c.text(r[-1])) for r in c.rows(t) if r and m[1] not in c.text(r[-1])]
        assert len(ns) == int(m[2]), (m[0], len(ns))
        grp.update({n: m[1] for n in ns})
    b, u = c.get(S, ZONE)
    seats, ms, d = {}, [], ''
    for r in c.rows(b):
        t = [c.text(x) for x in r]
        j = next((j for j, x in enumerate(r) if any('/giin/senkyoku/' in h and '#' not in h for h, _ in c.links(x, u))), None)
        if j is None or j > 2:
            continue
        if j == 2:
            d = t[0]
            seats[d] = int(t[1])
        url = c.links(r[j], u)[0][0]
        name, kana = t[j], t[j + 1].replace(' ', '')
        if ' ' in name:
            y = SEI[name.split(' ')[0]]
            assert kana.startswith(y), (name, kana)
            kana = y + ' ' + kana[len(y):]
        p = [[c.text(x).lstrip('….・') for x in q] for q in c.rows(c.get(S, url)[0])]
        f = {q[0]: q[1] for q in p if len(q) == 2 and q[0]}
        i = next((i for i, q in enumerate(p) if q[0] == '所属委員会'), None)
        # 議長と副議長は委員会に入らず、「第○代長野県議会議長」とだけ書いてある
        posts = [q[1] for q in p[i:] if len(q) == 2 and '委員会' in q[1] and q[0] in ('所属委員会', '')] if i is not None else \
            [re.search(r'副?議長$', q[1])[0] for q in p if len(q) == 2 and re.fullmatch(r'第\d+代長野県議会副?議長', q[1])]
        g = grp.get(c.key(name)) or ('無所属' if '無所属' in t[-1] else '')
        ms.append(dict(id='-'.join(re.search(r'/([^/]+)/([^/]+)\.html', url).groups()), name=name, kana=kana, group=g, district=d,
                       terms=int(re.search(r'\d+', f['当選回数'])[0]), posts=posts, url=url))
    return seats, ms


def questions():
    qs = []
    b, u = c.get(S, B + '/chosa/teireikai/index.html')
    for page, t in dict(c.links(b, u)).items():
        m = re.fullmatch(r'令和(\d+)年(\d+)月定例会', t)
        if not m or not (5, 6) <= (int(m[1]), int(m[2])) < (9, 1):
            continue
        url = next(h for h, x in c.links(*c.get(S, page)) if x.startswith('発言通告'))
        p = c.get(S, url)[0].split('id="tmp_inquiry"')[0]
        # 前半の表で「だれが・いつ・どの質問か」、後半の見出しと一覧で題名が分かる。順番と名前の両方で合わせる
        i = p.index('質問・質疑予定項目</h3>') if '質問・質疑予定項目</h3>' in p else p.index('質問・質疑予定項目')
        who, kind, d = [], None, None
        for h, cap, tr in re.findall(r'(?is)<h3[^>]*>(.*?)</h3>|<caption[^>]*>(.*?)</caption>|<tr\b[^>]*>(.*?)</tr>', p[:i]):
            if h:
                k = re.search('代表質問|一般質問', c.text(h))
                kind = k[0] if k else kind
            elif cap:
                k = re.search(r'(\d+)月(\d+)日', c.text(cap))
                d = z.day(2018 + int(m[1]), k[1], k[2])
            else:
                r = [c.text(x) for x in re.findall(r'(?is)<td\b[^>]*>(.*?)</td>', tr)]
                if len(r) >= 3 and re.fullmatch(r'\d+', r[0]):
                    who.append((re.sub(r'\s*\(.*', '', r[1]), r[2], kind, d))
        body = re.findall(r'(?is)<h4[^>]*>(.*?)</h4>(.*?)(?=<h4|<h3|<h2|$)', p[i:])
        assert len(who) == len(body), (url, len(who), len(body))
        for (n, g, k, d), (h, x) in zip(who, body):
            assert c.key(c.text(h)).startswith(c.key(n)), (url, n, c.text(h))
            it = re.findall(r'(?is)<li[^>]*>(.*?)</li>', x)
            qs.append(dict(date=d, kind=k, name=n, group=g, items=z.fold([(c.text(y), []) for y in it]), url=url))
    return qs


if __name__ == '__main__':
    seats, ms = members()
    qs = z.link(ms, questions())
    c.save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='長野市・上水内郡', span='2023年6月から2026年12月まで',
           how='県議会のページにある、議会ごとの「発言通告」から、代表質問と一般質問の題名を集めました。質問の前に出された予定なので、当日に変わったものがあるかもしれません。', limit=''))
