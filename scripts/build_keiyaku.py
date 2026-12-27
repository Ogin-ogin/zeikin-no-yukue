"""国が会社とどう契約したか(えらび方、手をあげた会社の数、予定の値段との割合、お金の内訳、次に頼んだ会社)をまとめる。
使い方: python -I -X utf8 scripts/build_keiyaku.py
元: https://rssystem.go.jp の 2026年度シート(2025年度の支出)。data/raw/rs/ に 5-1_*.csv(支出先), 5-2.csv(ブロックのつながり), 5-3.csv(費目・使途) を置く。
出力: data/keiyaku.json(ページ用) と data/keiyaku_list.json(検索用。1億円以上の契約)
"""
import collections, csv, glob, json, os, re, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [R + '/scripts', R + '/site']
from build_okane import AD, PR
from topics import TREE

# 契約方式等 → 種類。n=値段だけ / s=値段と中身 / k=案をくらべる / b=公募 / z=相手を決めて契約 / g=少額 / f=のっていない
HOW = {'一般競争契約（最低価格）': 'n', '指名競争契約（最低価格）': 'n', '一般競争契約（総合評価）': 's', '指名競争契約（総合評価）': 's', '随意契約（企画競争）': 'k', '随意契約（公募）': 'b',
       '随意契約（その他）': 'z', '随意契約（不落・不調）': 'z', '随意契約（少額）': 'g'}
CONS = {'7010401001556': 'アクセンチュア', '6010001030403': '三菱総合研究所', '1010401023102': 'PwCコンサルティング', '9010001027685': 'みずほリサーチ&テクノロジーズ', '4010001054032': '野村総合研究所',
        '2010001029085': 'ボストン・コンサルティング・グループ', '3010001076738': 'デロイト トーマツ', '7010001088960': 'デロイト トーマツ', '6010001107003': 'EYストラテジー・アンド・コンサルティング',
        '3010401011971': '三菱UFJリサーチ&コンサルティング', '8010001085296': 'アビームコンサルティング'}
AI = '6821'  # 文部科学省「次世代の学校・教育現場を見据えた先端技術の利活用推進」
sp = lambda s: ' '.join((s or '').split())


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
    seen, C, blk = set(), [], collections.defaultdict(list)
    for x in rd('5-1_*'):
        i, b, nm = x['予算事業ID'], x['支出先ブロック番号'], sp(x['支出先名'])
        if nm and num(x['支出先の合計支出額']):
            blk[i, b].append([nm, int(num(x['支出先の合計支出額']))])
        y, w = num(x['金額']), sp(x['契約概要'])
        k = (i, b, nm, w, y, x['契約方式等'])
        if not y or not w or k in seen or (spent.get(i) and y > spent[i] * 10):  # 事業の1年の額の10倍を超える行は桁まちがいの疑い
            continue
        seen.add(k)
        C.append(dict(id=i, b=b, name=nm, no=x['法人番号'], corp=x['法人種別'] in ('301', '302', '303', '304', '305'), what=w, y=int(y), how=x['契約方式等'], h=HOW.get(x['契約方式等'], 'f'), n=int(num(x['入札者数']) or 0), r=num(x['落札率（％）']), who=sp(x['府省庁']), pj=sp(x['事業名']),
                      why=sp(next(v for k2, v in x.items() if k2.startswith('一者応札')))))
    to = collections.defaultdict(list)
    for x in rd('5-2.csv'):
        if x['支出元の支出先ブロック'] and x['支出先の支出先ブロック']:
            to[x['予算事業ID'], x['支出元の支出先ブロック']].append(x['支出先の支出先ブロック'])
    hi = collections.defaultdict(collections.Counter)
    for x in rd('5-3.csv'):
        if num(x['金額']):
            hi[x['予算事業ID'], x['支出先ブロック番号'], sp(x['支出先名']), sp(x['契約概要'])][himoku(sp(x['費目']))] += int(num(x['金額']))

    def full(v):
        o = {k: v[k] for k in ('id', 'b', 'name', 'what', 'y', 'how', 'h', 'n', 'r', 'who', 'pj', 'why')}
        h = hi.get((v['id'], v['b'], v['name'], v['what']))
        if h and abs(sum(h.values()) - v['y']) <= v['y'] * .02:  # 内訳の合計が契約の額と合うときだけ使う
            o['uchi'] = dict(h)
        # 1つのブロックに会社が1つのときだけ、次に頼んだ会社を結びつける
        if len({n for n, _ in blk[v['id'], v['b']]}) == 1:
            o['to'] = [t for b in to[v['id'], v['b']] for t in dict.fromkeys(map(tuple, blk[v['id'], b]))]
        return o
    child = {(i, b) for (i, _), bs in to.items() for b in bs}  # よその会社から頼まれた分。国が直接えらんだ契約だけを数える
    C1 = [v for v in C if (v['id'], v['b']) not in child]
    ai = [full(v) for v in C1 if v['id'] == AI]
    ad = [dict(full(v), co=AD[v['no']]) for v in C1 if v['no'] in AD and v['h'] != 'g' and v['how'] != '補助金等交付' and (PR.search(v['what']) or v['id'] == '6908') and v['y'] >= 10**8]
    cons = collections.defaultdict(list)
    for v in C1:
        if v['no'] in CONS and v['h'] in 'nskbz':
            cons[CONS[v['no']]].append(v)
    cs = sorted((dict(name=k, y=sum(v['y'] for v in a), n=len(a), **{'r_' + q: w for q, w in rate(a).items()}) for k, a in cons.items()), key=lambda d: -d['y'])
    corp = [v for v in C1 if v['corp']]
    o = dict(year='2025年度', source='https://rssystem.go.jp/', stat={k: rate([v for v in corp if v['h'] in q]) for k, q in (('all', 'nsk'), ('n', 'n'), ('s', 's'), ('k', 'k'))},
             ai=sorted(ai, key=lambda v: -v['y']), ad=sorted(ad, key=lambda v: -v['y']), cons=cs)
    # トピックのページ用: 事業ごとに、国が会社に直接頼んだ大きな仕事
    want, tp = {i for a in TREE for s in a[3] for t in s[1] for i, _ in t[3]}, collections.defaultdict(list)
    for v in sorted(corp, key=lambda v: -v['y']):
        if v['id'] in want and v['h'] in 'nskbz':
            tp[v['id']].append(v)
    o['topics'] = {i: dict(n=len(a), y=sum(v['y'] for v in a), known=rate(a)['n'], one=rate(a)['one'], top=[[v['name'], v['what'], v['y'], v['h'], v['n'], v['r'] if v['h'] in 'ns' else None] for v in a[:5]]) for i, a in sorted(tp.items(), key=lambda t: int(t[0]))}
    L = sorted((v for v in corp if v['y'] >= 10**8 and v['h'] in 'nskbz'), key=lambda v: -v['y'])
    lst = dict(cols=['会社', '仕事', '金額(円)', 'えらび方', '手をあげた会社の数(0は記載なし)', '予定の値段に対する割合(%)', '役所', '事業の番号'], how={v: k for k, v in reversed(HOW.items())},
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
