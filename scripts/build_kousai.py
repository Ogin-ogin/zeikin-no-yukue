"""議長交際費のページから支出を読み、ページに書かれた合計・件数と照らして data/kousai.json を作る。
お悔やみ(香典・供花など)の説明には個人名と家族の死去が書かれているため、内容は載せず種類と金額だけにする。"""
import glob, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + '/scripts')
from questions import cell, nk
G = 'https://www.gikai.pref.fukuoka.lg.jp/site/gichou/kousaihi-'
GRIEF = re.compile('香典|供花|生花|弔|逝去|葬|お悔|献花|慰霊|病気|見舞|ご?母堂|ご?尊父')
KIND = {'贈答品等': '贈答品', '会費等': '会費'}
O, bad = [], []
for p in sorted(glob.glob(R + '/data/raw/fukuoka/kousai/*.html')):
    ym = os.path.basename(p)[:4]
    s = open(p, encoding='utf-8').read()
    if ym < '0704' or '支出内容等' not in s:  # 議会の一覧からリンクされている月だけ
        continue
    y, m, kind, items, tot, cnt = 2018 + int(ym[:2]), int(ym[2:]), None, [], None, None
    for tr in re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>', s):
        c = [nk(cell(x)).replace('\n', '') for x in re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>', tr)]
        if not c:
            continue
        a = re.sub(r'\s', '', c[0])
        num = lambda x: int(re.sub(r'\D', '', x) or 0)
        if a.startswith('合計'):
            tot, cnt = next(num(x) for x in c[1:] if re.search(r'\d', x)), num(a)
            continue
        i = next((i for i, x in enumerate(c) if re.match(r'\d+月\d+日', re.sub(r'\s', '', x))), None)
        if i is None or a.startswith('累計'):
            continue
        if i == 1:
            kind = KIND.get(a, a)
        md = list(map(int, re.findall(r'\d+', c[i])))[:2]
        g = GRIEF.search(kind + c[i + 3])
        items.append(dict(date=f'{y}-{md[0]:02d}-{md[1]:02d}', kind='お悔やみ・お見舞い' if g else kind, by=re.sub(r'\s', '', c[i + 1]), yen=num(c[i + 2]) if re.search(r'\d', c[i + 2]) else None,
                          what='お悔やみ・お見舞い(相手は省略)' if g else c[i + 3]))
    known, hid = sum(x['yen'] or 0 for x in items), [x for x in items if x['yen'] is None]
    # 金額が「-」の行(記念品)があるときは、合計との差をその行の分とみなす
    if len(items) != cnt or tot < known or (tot > known) != bool(hid):
        bad.append((ym, known, tot, len(items), cnt, len(hid)))
    O.append(dict(month=f'{y}-{m:02d}', total=tot, hidden_yen=tot - known, hidden_count=len(hid), items=items, url=G + ym + '.html'))
O.sort(key=lambda x: x['month'], reverse=True)
json.dump(O, open(R + '/data/kousai.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('月', len(O), '計', sum(x['total'] or 0 for x in O), '合わない月', bad)
sys.exit(bool(bad))
