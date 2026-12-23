"""東京・神奈川・大阪の議会の公式ページ(議員名簿と質問の一覧)を data/raw/giin/<県>/ に保存する。
使い方: python -X utf8 scripts/fetch_giin.py tokyo|kanagawa|osaka [--new]
保存済みのページは取り直さない(--new をつけると、一覧と今年のページだけ取り直す)。同時に開くのは4つまで。"""
import os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = R + '/data/raw/giin/'
T, K, O = 'https://www.gikai.metro.tokyo.lg.jp', 'https://www.pref.kanagawa.jp/gikai', 'https://www.pref.osaka.lg.jp'
NEW = '--new' in sys.argv
START = 2023  # いまの任期の始まり。福岡県と同じ2023年6月から集める


def get(pref, name, url, fresh=False, ext='html'):
    """本文を返す。ページがなければ None。"""
    p = f'{W}{pref}/{name}.{ext}'
    if os.path.exists(p) and not (fresh and NEW):
        b = open(p, 'rb').read()
        return b.decode('utf-8', 'replace') if b else None
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'zeikin-no-yukue/0.1'}), timeout=25) as r:
                b = r.read()
            break
        except urllib.error.HTTPError as x:
            if x.code == 404:
                b = b''
                break
            time.sleep(2 + i * 3)
        except OSError:
            time.sleep(2 + i * 3)
    else:
        raise SystemExit(f'取れませんでした {url}')
    time.sleep(.15)
    with open(p, 'wb') as f:
        f.write(b)
    return b.decode('utf-8', 'replace') if b else None


def every(jobs):
    with ThreadPoolExecutor(4) as x:
        return list(x.map(lambda j: get(*j), jobs))


def tokyo():
    z = get('tokyo', 'zone', T + '/membership/electoral-zone.html', True)
    ids = sorted(set(re.findall(r'href="(num\d+)\.html"', z)))
    every([('tokyo', 'm-' + i, f'{T}/membership/{i}.html') for i in ids])
    top = get('tokyo', 'top', T + '/netreport/', True)
    y1 = max(map(int, re.findall(r'href="(\d{4})/report', top)))
    reps = [(y1, n) for n in sorted(set(re.findall(rf'href="{y1}/(report\d+)/', top)))]
    for y in range(START, y1):
        s = get('tokyo', f'y{y}', f'{T}/netreport/{y}/')
        reps += [(y, n) for n in sorted(set(re.findall(r'href="(report\d+)/', s)))]
    idx = every([('tokyo', f'r{y}-{n}', f'{T}/netreport/{y}/{n}/') for y, n in reps])
    subs = [(y, n, k) for (y, n), s in zip(reps, idx) for k in sorted(set(re.findall(r'href="(\d+)\.html"', s or '')))]
    every([('tokyo', f'r{y}-{n}-{k}', f'{T}/netreport/{y}/{n}/{k}.html') for y, n, k in subs])
    print('tokyo', len(ids), '人', len(reps), '回', len(subs), 'ページ')


def kanagawa():
    every([('kanagawa', n, f'{K}/{p}.html', True) for n, p in (('name', 'p80005'), ('zone', 'p80275'), ('group', 'p307827'))])
    top = get('kanagawa', 'top', K + '/p80279.html', True)
    ps = [p for p in dict.fromkeys(re.findall(r'href="/gikai/(r\d\ddai[\d-]+_shitumonnkoumoku)\.html"', top)) if p >= 'r05dai2']
    every([('kanagawa', p, f'{K}/{p}.html') for p in ps])
    ids = sorted(set(re.findall(r'/gikai/(p\d+)\.html"', get('kanagawa', 'zone', K + '/p80275.html'))))
    every([('kanagawa', 'm-' + i, f'{K}/{i}.html') for i in ids])
    print('kanagawa', len(ps), '回', len(ids), 'ページ')


def osaka():
    B = O + '/o170010/gikai_somu'
    every([('osaka', n, u, True) for n, u in (('zone', B + '/sugatami20/index_senkyoku.html'), ('name', B + '/sugatami20/index50.html'), ('group', O + '/o170010/gikai_giji/giininfo/kaihakousei20.html'))])
    ids = sorted(set(re.findall(r'<a href="/o170010/gikai_somu/sugatami20/(\w+)\.html"', get('osaka', 'zone', ''))) - {'index', 'index50', 'index_senkyoku', 'sugatami20'})
    ms = every([('osaka', 'm-' + i, f'{B}/sugatami20/{i}.html') for i in ids])
    # 一般質問の「質問予定概要」(PDF)。議員のページに、任期中のものが並んでいる
    ps = sorted({u for s in ms if s for u in re.findall(r'href="(/documents/\d+/[^"/]+\.pdf)"', s[s.find('任期中の'):] if '任期中の' in s else '')})
    every([('osaka', 'p' + u[10:-4].replace('/', '-'), O + u, False, 'pdf') for u in ps])
    H = O + '/o170020/gikai_giji/honkaigi/'
    ys = every([('osaka', 'y8', H + 'honkaigi08.html', True), ('osaka', 'y7', H + 'honkaigi.html'), ('osaka', 'y6', O + '/o170020/honkaigir6.html')])
    ls = sorted({u for s in ys if s for u, t in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>([^<]*質問[^<]*)</a>', s)})
    every([('osaka', 'q-' + u.split('/')[-1][:-5], O + u) for u in ls])
    top = get('osaka', 'dtop', O + '/o170010/gikai_giji/dayori/index.html', True)
    ds = {n: u for u, n in re.findall(r'href="(/o170010/gikai_somu/dayori/?(\d{3})(?:\.html|/index\.html))"', top)}
    every([('osaka', 'dayori' + n, O + u) for n, u in ds.items()])
    print('osaka', len(ids), '人', len(ps), 'PDF', len(ls), '回', sorted(ds))


{'tokyo': tokyo, 'kanagawa': kanagawa, 'osaka': osaka}[sys.argv[1]]()
