"""兵庫県議会 → data/giin/hyogo.json。使い方: python -X utf8 scripts/pref/hyogo.py"""
import re, sys
from common import get, key, links, rows, save, text
from daimoku import clean, items, lines

S, B = 'hyogo', 'https://web.pref.hyogo.lg.jp/gikai/'
LIST, ZONE = B + 'giinshokai/shokai/50on/50on_ichiran23.html', B + 'giinshokai/shokai/senkyokubetsu/senkyo_ichiran.html'


def roster():
    post = {}
    b, u = get(S, B + 'iinkai/joniniinkai.html')
    pages = list(dict.fromkeys(v for v, t in links(b, u) if re.search(r'/joniniinkai/\w+/index\.html$', v))) + [B + 'iinkai/index/gikaiunei/uneiiinkai/index.html']
    for v in pages:
        p = get(S, v)[0]
        n = text(re.search(r'(?s)<h1.*?</h1>', p)[0])
        role = ''
        for r in rows(p):
            x = text(r[0]).replace(' ', '') if r else ''
            if x in ('委員長', '副委員長', '委員'):  # 役職のますがない行は、上の行と同じ役職
                role = x
            a = [i for c in r for i in re.findall(r'/50on/\w+/([\w-]+)\.html', c)]
            if a:
                post.setdefault(a[0], []).append(n + ('' if role == '委員' else f'({role})'))
    seats, ms, d = {}, [], None
    b, u = get(S, ZONE)
    for r in rows(b[b.index('<h1'):]):
        if len(r) < 5 and len(r) != 4 or '選挙区名' in text(r[0]):
            continue
        if len(r) == 5:
            m = re.match(r'(.+?)\s*\(定数(\d+)\)', text(r[0]))
            d = re.sub(r'^〃\s*', '神戸市', m[1]).replace(' ', '')
            seats[d] = int(m[2])
        n, k, t, g = r[-4:]
        v = links(n, u)
        if not v:
            print('?', d, [text(x) for x in r]); continue
        i = re.search(r'/([\w-]+)\.html', v[0][0])[1]
        ms.append(dict(id=i, name=clean(text(n)), kana=text(k), group=text(g), district=d, terms=int(text(t).rstrip('回')), posts=post.get(i, []), url=v[0][0]))
    return seats, ms


def questions(ms):
    who = {key(m['name']): m for m in ms}
    qs, log = [], []
    for y in (5, 6, 7, 8):
        for v, t in dict(links(*get(S, B + f'teireikai/r{y:02d}/index.html'))).items():
            m = re.match(r'令和(\d+)年(\d+)月第(\d+)回定例会', t)
            if not m:
                continue
            ix = [w for w, a in links(*get(S, v)) if a.startswith('代表・一般質問')]
            if not ix:
                print('代表・一般質問のページなし', t); continue
            pg = {}
            for w, a in links(*get(S, ix[0])):
                if '/shitsumon/' in w and '#' in w:
                    pg.setdefault(w.split('#')[0], []).append(a)
            for w, names in pg.items():
                p = get(S, w)[0]
                if not p:
                    print('404', w); continue
                if '/shitsugi' in w or w.endswith('/index.html'):  # 質疑は集めない
                    continue
                h = text(re.search(r'(?s)<h1.*?</h1>', p)[0])
                k = re.search(r'(代表質問|一般質問).*?(\d+)月(\d+)日', h)
                if not k:
                    print('?', w, h); continue
                q, n = p[p.index('<h1'):p.index('id="tmp_inquiry"')], 0
                for c in re.split(r'(?i)<th\b', q)[1:]:
                    rs = rows('<tr>' + c[c.index('</tr>'):]) if '</tr>' in c else []
                    rs = [r for r in rs if r]
                    if not rs:
                        continue
                    g = re.match(r'(.+?)\s*\((.+?)\)$', clean(text(rs[0][0])))
                    if not g:
                        print('??', w, text(rs[0][0])); continue
                    # 大見出し(I・II)と発言のしかたの行は、題名ではないので入れない
                    it = items([x for r in rs for x in lines(r[-1]) if not re.match(r'\W?発言方[式法]|(?:I{1,3}|IV|V)\s', x)], log)
                    n += 1
                    z = who.get(key(g[1]))
                    if not it:
                        print('題名なし', w, g[0]); continue
                    qs.append(dict(date=f'{2018 + int(m[1])}-{int(k[2]):02d}-{int(k[3]):02d}', kind=k[1], name=z['name'] if z else g[1], group=g[2], items=it, url=w, member=z['id'] if z else ''))
                if n != len(names):
                    print('人数ちがい', w, n, len(names))
            print(t, len(pg))
    return qs, log


if __name__ == '__main__':
    seats, ms = roster()
    qs, log = questions(ms) if 'roster' not in sys.argv else ([], [])
    if 'log' in sys.argv:
        for x in log: print(x)
        print('名簿にない', {q['name'] for q in qs if not q['member']})
    save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='神戸市中央区', span='2023年6月から2026年12月まで' if qs else '',
         how='兵庫県議会のホームページの「代表・一般質問」にある、日ごとの質問項目のページから集めました。', limit='2024年9月の定例会は、代表質問と一般質問のページがないので入っていません。質疑は入れていません。'))
