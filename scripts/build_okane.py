"""国が2025年度に払ったお金(行政事業レビュー 5-1 支出先)から、会社ごとの金額をまとめて data/okane.json を作る。
使い方: python -I -X utf8 scripts/build_okane.py  (先に data/raw/rs/5-1_*.csv を置く。元: https://rssystem.go.jp )
同じ事業・同じ支払いの段・同じ会社の行は1回だけ数える。会社は法人番号で見分ける。
"""
import collections, csv, glob, json, os, re

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 広告代理店と、そのグループの主な会社。法人番号 → 見せる名前
AD = {'8010401024011': '博報堂', '5010401143788': '電通', '6010401019178': '東急エージェンシー', '7011001029649': 'ジェイアール東日本企画', '1010401006924': 'オリコム',
      '4010601035588': '博報堂プロダクツ', '5010001086470': '電通デジタル', '2010001050792': '電通PRコンサルティング', '3010001035099': 'ADKマーケティング・ソリューションズ', '3010401076255': '読売広告社'}
PR = re.compile('広報|広告|ＰＲ|PR|啓発|周知|情報発信|機運|募集|番組|ＣＭ|CM|ＳＮＳ|SNS|キャンペーン|理解促進')


def num(v):
    return int(float(v)) if v else 0


def kind(v):
    """補助金の窓口 / 広報 / そのほか。契約のしかたと仕事の名前だけで機械的に分ける。"""
    how = ' '.join(d[2] for d in v['d'])
    what = ' '.join(d[0] for d in v['d'])
    if '補助金等交付' in how or '補助金事務局' in what:
        return 'hojo'
    return 'pr' if PR.search(what or v['role']) else 'other'


def read(path):
    csv.field_size_limit(10**9)
    seen, det = {}, collections.defaultdict(list)
    with open(path, encoding='utf-8-sig') as f:
        for x in csv.DictReader(f):
            nm = ' '.join(x['支出先名'].split())
            if not nm:
                continue
            k, a = (x['予算事業ID'], x['支出先ブロック番号'], nm), num(x['支出先の合計支出額'])
            if a:
                seen[k] = dict(id=k[0], n=nm, c=x['法人番号'], kind=x['法人種別'], y=a, p=' '.join(x['事業名'].split()), m=' '.join(x['府省庁'].split()), role=' '.join(x['事業を行う上での役割'].split()))
            if x['契約概要']:
                det[k].append([' '.join(x['契約概要'].split()), num(x['金額']), x['契約方式等']])
    return [dict(v, d=det[k]) for k, v in seen.items()]


def odd(rows, spent):
    """事業が1年に使ったお金の10倍を超える支払いは、桁の書きまちがいの疑いがあるので集計に入れない(国の資料は直せないので、外したことを残す)。"""
    return [v for v in rows if spent.get(v['id']) and v['y'] > spent[v['id']] * 10 and v['y'] >= 10**8]


def build(rows, spent):
    bad = odd(rows, spent)
    out = {id(v) for v in bad}
    rows = [v for v in rows if id(v) not in out]
    ad = []
    for c, n in AD.items():
        b = [v for v in rows if v['c'] == c]
        s = collections.Counter()
        for v in b:
            s[kind(v)] += v['y']
        top = sorted((v for v in b if kind(v) == 'pr'), key=lambda v: -v['y'])[:12]
        ad.append(dict(name=n, no=c, total=sum(s.values()), pr=s['pr'], hojo=s['hojo'], other=s['other'],
                       jobs=[dict(yen=v['y'], what=(v['d'][0][0] if v['d'] else v['role'])[:90], how=v['d'][0][2] if v['d'] else '', who=v['m'], pj=v['p'], id=v['id']) for v in top]))
    ad.sort(key=lambda a: -a['pr'])
    t, name = collections.Counter(), {}
    for v in rows:
        if v['kind'] == '301' and re.fullmatch(r'\d{13}', v['c']) and not v['c'].startswith('9999'):
            t[v['c']] += v['y']
            name.setdefault(v['c'], v['n'])
    big = [dict(name=name[c], no=c, total=y, jobs=[dict(yen=v['y'], who=v['m'], pj=v['p'], id=v['id']) for v in sorted((v for v in rows if v['c'] == c and v['kind'] == '301'), key=lambda v: -v['y'])[:3]]) for c, y in t.most_common(15)]
    return dict(year='2025年度', source='https://rssystem.go.jp/', ad=ad, big=big, dropped=[dict(name=v['n'], yen=v['y'], pj=v['p'], id=v['id'], spent=spent[v['id']]) for v in sorted(bad, key=lambda v: -v['y'])])


if __name__ == '__main__':
    with open(R + '/docs/data/rs/projects.json', encoding='utf-8') as f:
        spent = {x[0]: x[3] or x[4] for x in json.load(f)['rows']}
    o = build(read(glob.glob(R + '/data/raw/rs/5-1_*')[0]), spent)
    print('外した行', [(d['name'], d['yen'], d['pj'][:20], d['spent']) for d in o['dropped']])
    with open(R + '/data/okane.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    for a in o['ad']:
        print(a['name'], *(round(a[k] / 1e8, 1) for k in ('total', 'pr', 'hojo', 'other')))
        for j in a['jobs'][:7]:
            print('   ', round(j['yen'] / 1e8, 2), j['what'][:50], j['how'])
    for b in o['big']:
        print(b['name'], round(b['total'] / 1e8), [(j['pj'][:22], round(j['yen'] / 1e8)) for j in b['jobs']])
