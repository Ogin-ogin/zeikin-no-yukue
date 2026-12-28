"""静岡県議会 → data/giin/shizuoka.json。使い方: python -X utf8 scripts/pref/shizuoka.py"""
import re, sys
from common import get, key, links, rows, save, text
from daimoku import clean, items, lines

S, B = 'shizuoka', 'https://www.pref.shizuoka.jp/kensei/kengikai/'
LIST, ZONE = B + 'giinshokai/1068855/index.html', B + 'giinshokai/1054942.html'
NOTES = 'https://www2.pref.shizuoka.jp/all/ggiji.nsf/WebView1?OpenView'
GROUPS = ('自民改革会議', 'ふじのくに県民クラブ', '公明党静岡県議団', '無所属')


def roster():
    kana = {}
    for u, t in links(*get(S, LIST)):
        m = re.search(r'/1068855/(\d+)\.html$', u)
        k = re.match(r'(.+?)\((.+?)\)$', t)
        if m and k:
            kana[m[1]] = (clean(k[1]), clean(k[2]))
    seats, ms, d = {}, [], None
    b, u = get(S, ZONE)
    for r in rows(b[b.index('<caption>選挙区・会派別'):]):
        if len(r) != 7 or text(r[0]) in ('選挙区', '計'):
            continue
        x = re.sub(r'\s*\(旧.*', '', text(r[0]))  # 「浜松市中央区 (旧 浜松市中区)」は、いまの選挙区名にまとめる
        if x:
            d = x
            seats.setdefault(d, 0)
            seats[d] += int(text(r[1]) or 0)
        for g, c in zip(GROUPS, r[3:]):
            for v, t in links(c, u):
                i = re.search(r'(\d+)\.html$', v)[1]
                f = {text(a): z for a, z in re.findall(r'(?s)<dt>(.*?)</dt>\s*<dd>(.*?)</dd>', get(S, B + f'giinshokai/1068855/{i}.html')[0])}
                assert text(f['所属会派']).replace(' ', '') == g and text(f['選出選挙区']).split('(')[0].strip() == d.split('(')[0], (t, text(f['所属会派']), text(f['選出選挙区']), d)
                n = re.search(r'(\d+)回', text(f.get('当選回数', '')))
                ps = [re.sub(r' 委員$', '', re.sub(r' (副?委員長)$', r'(\1)', p)) for k in f if re.search('委員会|議長|監査', k) for p in lines(f[k])]
                ms.append(dict(id=i, name=kana[i][0], kana=kana[i][1], group=g, district=d, terms=int(n[1]) if n else None, posts=ps, url=B + f'giinshokai/1068855/{i}.html'))
    assert {m['id'] for m in ms} == set(kana), set(kana) - {m['id'] for m in ms}
    return seats, ms


def notes():
    """会議録の目次から {(年, 月): {名前: 代表質問か一般質問}}。"""
    out = {}
    b, u = get(S, NOTES)
    for v, t in links(b, u):
        m = re.search(r'令和(\d+)年(\d+)月静岡県議会定例会', t)
        if m and 'Expand=' in v and int(m[1]) >= 5:
            n = re.search(r'Expand=(\d+)', v)[1]
            x = text(get(S, f'{NOTES}&Start={n}&Count=80&Expand={n}')[0])
            out[2018 + int(m[1]), int(m[2])] = {n: k for n, k in re.findall(r'(\S+ ?\S*)\([^()]*\)\((代表質問|一般質問)\)', x)}
    return out


def questions(ms):
    who = {key(m['name']): m['id'] for m in ms}
    nt, qs, log = notes(), [], []
    b, u = get(S, B + 'gikaiugoki/1043903/index.html')
    for v, t in dict(links(b, u)).items():
        m = re.match(r'令和(\d+)年(\d+)月定例会の日程', t)
        if not m or not (2023, 6) <= (2018 + int(m[1]), int(m[2])) <= (2026, 12):
            continue
        y, mon = 2018 + int(m[1]), int(m[2])
        s, su = get(S, v)
        for w, a in links(s[:s.index('id="reference"')], su):
            d = re.match(r'(\d+)月(\d+)日質問', a)
            if not d:
                continue
            p, _ = get(S, w)
            head = text(re.search(r'(?s)<h1.*?</h1>', p)[0])
            hk = set(re.findall('代表質問|一般質問', head))
            q = p[p.index('<h1'):p.index('id="reference"')]
            for h, c in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|<div [^>]*$|\Z)', q):
                g = re.match(r'(.+?)\s*議員\s*\((.+)\)$', clean(text(h)))
                if not g:
                    print('?', head, text(h)); continue
                n = key(g[1])
                # 1日に両方あった日は、だれが代表質問かがページに書いていないので、会議録の目次で確かめる
                k = next(iter(hk)) if len(hk) == 1 else {key(a): z for a, z in nt.get((y, mon), {}).items()}.get(n)
                if not k:
                    print('種類がわからない', d[0], head, g[0]); continue
                ls = [x for x in lines(re.sub(r'(?s)<ul class="objectlink">.*?</ul>|<h3.*?</h3>', '', c))]
                mem = who.get(n, '')
                qs.append(dict(date=f'{y}-{int(d[1]):02d}-{int(d[2]):02d}', kind=k, name=next((z['name'] for z in ms if z['id'] == mem), g[1]), group=g[2].replace(' ', ''), items=items(ls, log), url=w, member=mem))
    sp = {key(n): n for v in nt.values() for n in v if ' ' in n}
    for q in qs:  # いまの名簿にない人の名前は、会議録の目次で姓と名のあいだを知る
        q['name'] = q['name'] if q['member'] else sp.get(key(q['name']), q['name'])
    return qs, log


if __name__ == '__main__':
    seats, ms = roster()
    qs, log = questions(ms) if 'roster' not in sys.argv else ([], [])
    if 'log' in sys.argv:
        for x in log: print(x)
        print('名簿にない', {q['name'] for q in qs if not q['member']})
    save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='静岡市葵区', span='2023年6月から2026年12月まで' if qs else '',
         how='静岡県議会のホームページの「県議会の日程・質問議員」にある、日ごとの質問項目のページから集めました。代表質問と一般質問が両方あった日は、だれがどちらかを県議会の会議録の目次で確かめました。', limit='2026年12月7日の3人の質問は、まだ入っていません(代表質問か一般質問かを、まだ会議録で確かめられないため)。'))
