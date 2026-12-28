"""熊本県議会の公式ページから data/giin/kumamoto.json を作る。使い方: python -X utf8 scripts/pref/kumamoto.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
S, G = 'kumamoto', 'https://www.pref.kumamoto.jp/site/gikai/'
LIST, ZONE, SEATS = G + '51858.html', G + '51860.html', G + '7855.html'
hira = lambda s: ''.join(chr(ord(x) - 96) if 'ァ' <= x <= 'ヶ' else x for x in s)


def roster():
    seats = {}
    for r in c.rows(c.get(S, SEATS)[0]):
        for a, n in zip(r[::2], r[1::2]):
            if re.fullmatch(r'\d+人', c.text(n)):
                a = c.text(a)
                seats[re.sub(r'^(.+)市・郡$', r'\1市・\1郡', a)] = int(c.text(n)[:-1])
    ms = []
    b, u = c.get(S, G + '51859.html')  # 会派別(いちばん新しい名簿)
    for r in c.rows(b):
        if len(r) != 5 or c.text(r[0]) == '会派':
            continue
        url = c.links(r[1], u)[0][0]
        p, _ = c.get(S, url)
        h = re.search(r'<h2[^>]*>\s*([^<（(]+)[（(]([ァ-ヶー 　]+)[）)]', p)
        d = {c.text(x[0]): x[1] for x in c.rows(p) if len(x) == 2}
        posts = [c.text(x) for x in re.split(r'<br[^>]*>|</p>|</div>', d['所属委員会等']) if c.text(x)]
        posts = [re.sub(r'^(.+委員会)(副?委員長)$', r'\1(\2)', x).replace('厚生環境常任', '厚生常任') for x in posts]
        assert c.text(d['選挙区']) == c.text(r[3]) and c.text(d['会派']) == c.text(r[0]) and c.key(h[1]) in c.key(c.text(r[1])), url
        ms.append(dict(id=url.split('/')[-1][:-5], name=c.text(h[1]), kana=hira(c.text(h[2])), group=c.text(r[0]), district=c.text(r[3]),
                       terms=int(c.text(r[4])[:-1]), posts=posts, url=url))
    return seats, ms


def questions(ms):
    ix, qs = {c.key(m['name']): m['id'] for m in ms}, []
    b, u = c.get(S, G + 'list4-19.html', fresh='--fresh' in sys.argv)
    for h, t in c.links(b, u):
        m = re.fullmatch(r'令和(\d+)年(\d+)月定例会質問項目', t)
        if not m or (int(m[1]), int(m[2])) < (5, 5):
            continue
        b, _ = c.get(S, h)
        for r in c.rows(b):
            d = re.search(r'(\d{4}|令和\d+)年(\d+)月(\d+)日', c.text(r[0])) if r else None
            pdf = [(x, y) for x, y in c.links(''.join(r), h) if '.pdf' in x and '議員' in y]
            if not d or not pdf:
                print('読まない行', h, [c.text(x)[:30] for x in r]) if d else None
                continue
            year = int(d[1]) if d[1].isdigit() else 2018 + int(d[1][2:])
            x = c.pdf_text(S, pdf[0][0])
            name = re.search(r'議員名\s*(.+)', x)
            kind = re.search(r'(代表質問|一般質問)', c.text(' '.join(r[1:2])) + x)[1]
            out, on = [], False
            for y in '\n'.join(z.split('質 問 日')[0] for z in x.split('質問項目')[1:]).split('\n'):
                y = y.strip()
                n = re.match(r'(\d+)[\s.．、]*(\D.*)', y)
                if n and int(n[1]) == len(out) + 1:
                    out.append(n[2].strip())
                    on = True
                elif not y or re.match(r'[(（]\s*\d+|[①-⑳]|[ア-ン][\s　]', y):
                    on = False
                elif on:
                    out[-1] += y
            qs.append(dict(date=f'{year}-{int(d[2]):02}-{int(d[3]):02}', kind=kind, name=re.sub(r'\s+', ' ', name[1]).strip() if name else re.sub(r'議員.*', '', pdf[0][1]),
                           group=c.text(r[2]), items=[re.sub(r'(?<=[ぁ-ヶ一-龥々ー]) +(?=[ぁ-ヶ一-龥々ー])', '', y) for y in out], url=pdf[0][0], member=ix.get(c.key(name[1]) if name else '', '') or ix.get(c.key(re.sub(r'議員.*', '', pdf[0][1])), '')))
    return qs


def span(qs):
    a, b = min(q['date'] for q in qs), max(q['date'] for q in qs)
    return '{}年{}月から{}年{}月まで'.format(a[:4], int(a[5:7]), b[:4], int(b[5:7]))


if __name__ == '__main__':
    seats, ms = roster()
    qs = questions(ms)
    c.save(S, seats, ms, qs, dict(asof='2026-12-28', span=span(qs), list=LIST, zone=ZONE, unit='期', ex='熊本市第一、天草市・天草郡', how='県議会のサイトの「質問項目」にのっている、議員ごとの PDF から、代表質問と一般質問の大きい項目の題名を集めました。', limit='2026年8月の会は、県議会のサイトに代表質問の3人分だけがのっています。'))
