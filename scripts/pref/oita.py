"""大分県議会の公式ページから data/giin/oita.json を作る。使い方: python -X utf8 scripts/pref/oita.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
S, G = 'oita', 'https://www.pref.oita.jp/site/gikai/'
LIST = G + 'giin-senkyokubetsu.html'


def roster():
    seats, ms, dist = {}, [], None
    b, u = c.get(S, LIST)
    for r in c.rows(b):
        t = [c.text(x) for x in r]
        m = re.fullmatch(r'(\S+?)\((\d+)人\)', t[0]) if t else None
        if m:
            dist, r, t = m[1], r[1:], t[1:]
            seats[dist] = int(m[2])
        if len(t) != 4 or not re.fullmatch(r'\d+', t[3]):
            continue
        url = c.links(r[0], u)[0][0]
        pid = re.search(r'giin-(\w+)\.html#(\w+)', url)
        ms.append(dict(id=f'{pid[1]}-{pid[2]}', name=t[0], kana=t[1], group=t[2], district=dist, terms=int(t[3]), posts=[], url=url))
    b, u = c.get(S, G + 'iinkai.html')
    for h, t in c.links(b, u):
        m = re.match(r'(\S+委員会)名簿', t)
        if not m or '.pdf' not in h:
            continue
        x = re.sub(r'\s', '', c.pdf_text(S, h).split('大分県議会')[-1]).replace('𠮷', '吉')
        n = int(re.search(r'名簿(\d+)名', x)[1])
        k = 0
        for a in ms:
            f = re.search(r'(副?委員長|委員)' + re.escape(re.sub(r'\s', '', a['name']).replace('𠮷', '吉')), x)
            if f:
                a['posts'].append(m[1] + ('' if f[1] == '委員' else f'({f[1]})'))
                k += 1
        assert n == k, (m[1], n, k)
    return seats, ms


def questions(ms):
    ix, qs = {c.key(m['name']): m['id'] for m in ms}, []
    urls = {}
    for p in ('list10000-10030.html', 'situmon-kako.html'):
        b, u = c.get(S, G + p, fresh='--fresh' in sys.argv)
        for h, _ in c.links(b, u):
            m = re.search(r'/r(\d+)-(\d)-?tei-situmon', h)
            if m and (int(m[1]), int(m[2])) >= (5, 2):
                urls[h] = 1
    for url in urls:
        b, _ = c.get(S, url)
        for x in re.split(r'<h3[^>]*>', b)[1:]:
            x = x.split('<h2')[0]
            d = re.match(r'(代表質問|一般質問)\S*?\(令和(\d+|元)年(\d+)月(\d+)日', c.text(x.split('</h3>')[0]).replace(' ', ''))
            if not d:
                continue
            for r in c.rows(re.split('質疑順|質疑者', x)[0]):  # 決算などの「質疑」の表はとらない
                if len(r) != 4 or c.text(r[2]) == '質問者':
                    continue
                items = [c.text(y) for y in re.split(r'<br[^>]*>|</p>|</div>', r[3])]
                items = [re.sub(r'^\d+[ .]*', '', y) for y in items if re.match(r'\d+[ .]*\D', y)]
                name = c.text(r[2])
                assert items, (url, name)
                qs.append(dict(date=f'{2018 + int(d[2])}-{int(d[3]):02}-{int(d[4]):02}', kind=d[1], name=name, group=c.text(r[1]),
                               items=[y for y in items if not re.fullmatch('その他(について)?', y)], url=url, member=ix.get(c.key(name), '')))
    return qs


def span(qs):
    a, b = min(q['date'] for q in qs), max(q['date'] for q in qs)
    return '{}年{}月から{}年{}月まで'.format(a[:4], int(a[5:7]), b[:4], int(b[5:7]))


if __name__ == '__main__':
    seats, ms = roster()
    qs = questions(ms)
    c.save(S, seats, ms, qs, dict(asof='2026-12-28', span=span(qs), list=LIST, zone=G + 'gaiyou-teisu.html', unit='回', ex='別府市、中津市', how='県議会のサイトの「本会議での質問事項」にのっている、代表質問と一般質問の大きい項目の題名を集めました。', limit=''))
