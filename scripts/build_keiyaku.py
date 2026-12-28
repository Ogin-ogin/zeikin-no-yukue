"""国が会社とどう契約したか(えらび方、手をあげた会社の数、予定の値段との割合、お金の内訳、次に頼んだ会社)をまとめる。
使い方: python -I -X utf8 scripts/build_keiyaku.py
元: https://rssystem.go.jp の 2026年度シート(2025年度の支出)。data/raw/rs/ に 5-1_*.csv(支出先), 5-2.csv(ブロックのつながり), 5-3.csv(費目・使途) を置く。
出力: data/keiyaku.json(ページ用) と data/keiyaku_list.json(検索用。1億円以上の契約)
"""
import collections, csv, glob, json, os, re, statistics, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [R + '/scripts', R + '/site']
from build_okane import AD, PR
from topics import TREE

# 契約方式等 → 種類。n=値段だけ / s=値段と中身 / k=案をくらべる / b=公募 / z=相手を決めて契約 / u=入札で決まらず話し合い / g=少額 / f=のっていない
# t=教科書(教育委員会などがえらんだ本を、作った会社から国が買う。「くらべずに相手を決めた」と出すと誤解になる)
HOW = {'一般競争契約（最低価格）': 'n', '指名競争契約（最低価格）': 'n', '一般競争契約（総合評価）': 's', '指名競争契約（総合評価）': 's', '随意契約（企画競争）': 'k', '随意契約（公募）': 'b',
       '随意契約（その他）': 'z', '随意契約（不落・不調）': 'u', '随意契約（少額）': 'g'}
CONS = {'7010401001556': 'アクセンチュア', '6010001030403': '三菱総合研究所', '1010401023102': 'PwCコンサルティング', '9010001027685': 'みずほリサーチ&テクノロジーズ', '4010001054032': '野村総合研究所',
        '2010001029085': 'ボストン・コンサルティング・グループ', '3010001076738': 'デロイト トーマツ', '7010001088960': 'デロイト トーマツ', '6010001107003': 'EYストラテジー・アンド・コンサルティング',
        '3010401011971': '三菱UFJリサーチ&コンサルティング', '8010001085296': 'アビームコンサルティング'}
AI = '6821'  # 文部科学省「次世代の学校・教育現場を見据えた先端技術の利活用推進」
GOV = re.compile('示達|(省|庁|局|本省|事務所|総監部|裁判所)$|^(厚生労働|国土交通|農林水産|文部科学|経済産業|法務|財務|外務|防衛|環境|総務)省（|気象衛星センター|国土技術政策総合研究所|国土地理院|管区|気象台|^内閣(府|官房)')
isgov = lambda n, kind: kind != '201' and not HOJIN.search(n) and bool(kind == '101' or GOV.search(n))
HOJIN = re.compile('法人|会社|国際連合|国連|放送協会|共同提案体|^個人')  # 名前が「局」「事務所」で終わっても、国の役所ではない先
DOKU = re.compile('^(独立行政法人|国立研究開発法人)')
KIKIN = re.compile('基金(への)?(の)?(造成|設置|追加|交付)|基金事業(への交付|の運営)|基金 ?の運営|基金補助金|基金を造成|過年度造成基金')
MADO = re.compile('事務局|支払等の事務|補助金(等)?交付事務|補助金の交付事務|係る事務$|の執行及び管理')
SKIP = re.compile('^(その他|個人|申請者|業務経費|一般管理費|通翻訳者|研究者Ａ|執行残|人件費|事業費)|繰入れ|ほか[０-９0-9]+件|事業主[Ａ-ＺA-Z]|所有者?[Ａ-ＺA-Z]|^民間会社|^研究者|^Ａ株式会社')
sp = lambda s: ' '.join((s or '').split())
# 会社かどうか。元の資料には法人種別が空の行があるので、そのときは名前で見る(空を数えないと、大きな会社の契約がもれる)
iscorp = lambda n, kind: kind in ('301', '302', '303', '304', '305') or (not kind and bool(re.search(r'会社|\(株\)|（株）|㈱', n)) and not SKIP.search(n))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def himoku(k):
    """費目の名前 → 見せる分け方。"""
    for p, n in (('再委託|外部委託|^委託費', 'itaku'), ('人件費', 'hito'), ('消費税', 'zei'), ('管理費', 'kanri'), ('広告|制作|掲載|発信', 'koukoku')):
        if re.search(p, k):
            return n
    return 'hoka'


def rd(p):
    csv.field_size_limit(10**9)
    with open(glob.glob(f'{R}/data/raw/rs/{p}')[0], encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)


def rate(c):
    """手をあげた会社の数が分かる競争のうち、1社だけだった割合。"""
    x = [v for v in c if v['h'] in 'nsk' and v['n']]
    one = [v for v in x if v['n'] == 1]
    return dict(n=len(x), one=len(one), yen=sum(v['y'] for v in x), one_yen=sum(v['y'] for v in one))


def main():
    with open(R + '/docs/data/rs/projects.json', encoding='utf-8') as f:
        spent = {x[0]: x[3] or x[4] for x in json.load(f)['rows']}
    # 桁まちがいの疑い: 1つの契約が事業の1年分の額を超える、または1つのかたまりの合計が1.5倍を超える(0が3つ多い例があった)
    # 役所の中で移しただけのかたまりと、独立行政法人(自分でかせいだお金なども額に入る)は、2倍までなら外さない
    tot, bad, soft = {}, set(), set()
    for x in rd('5-1_*'):
        if isgov(sp(x['支出先名']), x['法人種別']) or DOKU.search(sp(x['支出先名'])):
            soft.add((x['予算事業ID'], x['支出先ブロック番号']))
        if num(x['ブロックの合計支出額']):
            tot[x['予算事業ID'], x['支出先ブロック番号']] = num(x['ブロックの合計支出額'])
    bad = {k for k, y in tot.items() if spent.get(k[0]) and y > spent[k[0]] * (2 if k in soft else 1.5) and y >= 10**8} | {('1543', 'F')}  # 1543のFは、同じ事業のEと同じ書きまちがい(0が3つ多い)と見て手で外した
    role, fund = {}, {}
    GG, seen, C, blk = set(), set(), [], collections.defaultdict(list)
    for x in rd('5-1_*'):
        i, b, nm = x['予算事業ID'], x['支出先ブロック番号'], sp(x['支出先名'])
        if (i, b) in bad:
            continue
        r = sp(x['事業を行う上での役割'])
        if r:
            role[i, b] = 'k' if KIKIN.search(r) else 'm' if MADO.search(r) else ''
            if role[i, b] == 'k':
                m = re.search(r'(前年度末|令和7年度末)?基金残高[：:]?\s*([\d,]+)[（(]?千円', r)
                fund.setdefault(i, {})[b] = [int(num(x['ブロックの合計支出額']) or 0), m and m[1] or '', int(m[2].replace(',', '')) * 1000 if m else None]
        if nm and num(x['支出先の合計支出額']):
            blk[i, b].append([nm, int(num(x['支出先の合計支出額']))])
        if isgov(nm, x['法人種別']):
            GG.add((i, b, nm))
        y, w = num(x['金額']), sp(x['契約概要'])
        k = (i, b, nm, w, y, x['契約方式等'])
        if not y or not w or k in seen or (spent.get(i) and y > spent[i] * 1.02):
            continue
        seen.add(k)
        C.append(dict(id=i, b=b, name=nm, no=x['法人番号'], corp=iscorp(nm, x['法人種別']), what=w, y=int(y), how=x['契約方式等'], h='t' if i == '1495' and '教科書の編集及び発行' in w else HOW.get(x['契約方式等'], 'f'), n=int(num(x['入札者数']) or 0), r=num(x['落札率（％）']), who=sp(x['府省庁']), pj=sp(x['事業名']),
                      why=sp(next(v for k2, v in x.items() if k2.startswith('一者応札')))))
    to = collections.defaultdict(list)
    for x in rd('5-2.csv'):
        if x['支出元の支出先ブロック'] and x['支出先の支出先ブロック']:
            to[x['予算事業ID'], x['支出元の支出先ブロック']].append(x['支出先の支出先ブロック'])
    hi = collections.defaultdict(collections.Counter)
    for x in rd('5-3.csv'):
        if num(x['金額']):
            hi[x['予算事業ID'], x['支出先ブロック番号'], sp(x['支出先名']), sp(x['契約概要'])][himoku(sp(x['費目']))] += int(num(x['金額']))

    nc = collections.Counter((v['id'], v['b']) for v in C)

    def full(v):
        o = {k: v[k] for k in ('id', 'b', 'name', 'what', 'y', 'how', 'h', 'n', 'r', 'who', 'pj', 'why')}
        h = hi.get((v['id'], v['b'], v['name'], v['what']))
        if h and abs(sum(h.values()) - v['y']) <= v['y'] * .02:  # 内訳の合計が契約の額と合うときだけ使う
            o['uchi'] = dict(h)
        # 1つのブロックに会社が1つ、契約も1つのときだけ、次に頼んだ会社を結びつける
        if len({n for n, _ in blk[v['id'], v['b']]}) == 1 and nc[v['id'], v['b']] == 1:
            o['to'] = [t for b in to[v['id'], v['b']] for t in dict.fromkeys(map(tuple, blk[v['id'], b]))]
        return o
    # 国の役所(本省から地方の局へ回しただけの分)を飛びこえて、国が直接払った先かどうかを見る
    up = collections.defaultdict(set)
    for (i, a), bs in to.items():
        for b in bs:
            up[i, b].add(a)
    gov = {k for k, v in blk.items() if (n := [a for a, _ in v if not a.startswith('その他')]) and all((k + (a,)) in GG for a in n)}

    def direct(i, b, seen=()):
        return all((i, a) in gov and a not in seen and direct(i, a, seen + (b,)) for a in up[i, b])
    C1 = [v for v in C if (v['id'], v['b']) not in gov and direct(v['id'], v['b'])]  # 国が直接えらんだ契約だけを数える
    ai = [full(v) for v in C1 if v['id'] == AI]
    ad = [dict(full(v), co=AD[v['no']]) for v in C1 if v['no'] in AD and v['h'] != 'g' and v['how'] != '補助金等交付' and (PR.search(v['what']) or v['id'] in ('6908', '20963')) and v['y'] >= 10**8]
    cons = collections.defaultdict(list)
    for v in C1:
        if v['no'] in CONS and v['h'] in 'nskbzu':
            cons[CONS[v['no']]].append(v)
    cs = sorted((dict(name=k, y=sum(v['y'] for v in a), n=len(a), **{'r_' + q: w for q, w in rate(a).items()}) for k, a in cons.items()), key=lambda d: -d['y'])
    corp = [v for v in C1 if v['corp']]
    big1 = [v for v in corp if v['h'] in 'nsk' and v['n'] == 1 and v['y'] >= 10**9]  # 10億円以上で1社だけ。理由の欄が空の件数も数える
    o = dict(year='2025年度', source='https://rssystem.go.jp/', stat={k: rate([v for v in corp if v['h'] in q]) for k, q in (('all', 'nsk'), ('n', 'n'), ('s', 's'), ('k', 'k'))},
             ai=sorted(ai, key=lambda v: -v['y']), ad=sorted(ad, key=lambda v: -v['y']), cons=cs)
    o['big1'] = [len(big1), sum(not v['why'] for v in big1)]
    o['acn'] = [[v['y'], v['r'], v['why']] for v in big1 if v['id'] == '5886' and v['no'] == '7010401001556' and v['y'] > 10**10]
    # トピックのページ用: 事業ごとに、国が会社に直接頼んだ大きな仕事
    want, tp = {i for a in TREE for s in a[3] for t in s[1] for i, _ in t[3]}, collections.defaultdict(list)
    for v in sorted(corp, key=lambda v: -v['y']):
        if v['id'] in want and v['h'] in 'nskbzut':
            tp[v['id']].append(v)
    # 手をあげた会社の数と、値段(上限に対する割合)
    o['kazu'] = []
    for q in (1, 2, 3, 4):
        a = [v['r'] for v in corp if v['h'] in 'ns' and v['r'] and 1 < v['r'] <= 100 and (v['n'] == q or q == 4 and v['n'] > 4)]
        o['kazu'].append([q, len(a), round(statistics.median(a), 1), round(sum(r >= 99 for r in a) / len(a) * 100)])
    # 補助金の窓口: 受け取ったうち、配った分と、事務に使った分
    md = collections.defaultdict(lambda: [0, 0])
    for x in rd('5-3.csv'):
        k = (x['予算事業ID'], x['支出先ブロック番号'])
        if k in (('21055', 'A'), ('20829', 'A'), ('7153', 'F')) and num(x['金額']):
            md[k][0 if sp(x['費目']) in ('補助金', '事業費') else 1] += int(num(x['金額']))
    o['mado'] = {i: v for (i, _), v in md.items()}
    # 渡した先(国の役所は飛ばす)と、その次の先。同じ名前は合わせる
    pay, yk = collections.defaultdict(lambda: ({}, {})), {}
    for (i, b), v in blk.items():
        if i not in want or (i, b) in gov:
            continue
        d = direct(i, b)
        if not d and not any((i, a) not in gov and direct(i, a) for a in up[i, b]):
            continue
        t = pay[i][0 if d else 1]
        for n, y in dict.fromkeys(map(tuple, v)):
            if not SKIP.search(n) and (i, b, n) not in GG and y <= (spent.get(i) or 0) * (2 if DOKU.search(n) else 1.01):
                t[n] = t.get(n, 0) + y
                yk[i, n] = yk.get((i, n)) or role.get((i, b), '')
    hist, now = collections.defaultdict(dict), {}
    for x in rd('2-1*'):
        i, n = x['予算事業ID'], x['予算年度']
        if i in want and n:
            g = lambda k: num(x[k + '（一般会計・特別会計合計）']) or 0
            if n == '2026' and i not in now and (g('当初予算') or g('前年度から繰越し')):
                now[i] = [int(g('当初予算')), int(g('前年度から繰越し'))]
            elif n < '2026' and g('執行額'):
                hist[i].setdefault(n, int(g('執行額')))
    top = lambda i, d: sorted(([a, y, yk[i, a]] for a, y in d.items()), key=lambda t: -t[1])[:5]
    o['money'] = {i: dict(hist=dict(sorted(hist[i].items())), now=now.get(i), to=top(i, pay[i][0]), next=top(i, {n: y for n, y in pay[i][1].items() if pay[i][0].get(n) != y}), fund=next(iter(sorted((f for f in fund.get(i, {}).values() if f[0] >= spent[i] * .4), key=lambda f: -f[0])), None)) for i in sorted(want, key=int)}
    o['topics'] = {i: dict(n=len(a), y=sum(v['y'] for v in a), known=rate(a)['n'], one=rate(a)['one'], top=[[v['name'], v['what'], v['y'], v['h'], v['n'], v['r'] if v['h'] in 'ns' else None] for v in a[:5]]) for i, a in sorted(tp.items(), key=lambda t: int(t[0]))}
    L = sorted((v for v in corp if v['y'] >= 10**8 and v['h'] in 'nskbzut'), key=lambda v: -v['y'])
    lst = dict(cols=['会社', '仕事', '金額(円)', 'えらび方', '手をあげた会社の数(0は記載なし)', '予定の値段に対する割合(%)', '役所', '事業の番号'], how={'t': '随意契約(教科書の購入)', **{v: k for k, v in reversed(HOW.items())}},
               rows=[[v['name'], v['what'][:80], v['y'], v['h'], v['n'], v['r'] if v['h'] in 'ns' and v['r'] else None, v['who'], v['id']] for v in L])
    for n, d, ind in (('keiyaku', o, 1), ('keiyaku_list', lst, None)):
        with open(f'{R}/data/{n}.json', 'w', encoding='utf-8', newline='\n') as f:
            json.dump(d, f, ensure_ascii=False, indent=ind, separators=None if ind else (',', ':'))
    return o, lst


if __name__ == '__main__':
    o, L = main()
    print(o['stat'], len(L['rows']), os.path.getsize(R + '/data/keiyaku_list.json'))
    for a in o['ai']:
        print(a['name'], a['y'], a['h'], a['n'], a['r'], a.get('uchi'), a.get('to'))
    print('---')
    for a in o['ad']:
        print(a['co'], a['id'], a['b'], round(a['y'] / 1e8, 1), a['what'][:34], a['h'], a['n'], a['r'], a.get('uchi'), (a.get('to') or [])[:10])
    for c in o['cons']:
        print(c)
