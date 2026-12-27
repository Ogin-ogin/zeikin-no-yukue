"""47都道府県の借金と貯金の残りを data/kashi.json にする(総務省 2024年度の決算。金額は千円)。
元の表は data/raw/ken/ に置く。使い方: python -X utf8 scripts/build_kashi.py  (要 openpyxl。build_ken.py のあと)
47都道府県の合計が、表の合計の行と合わないときは、書き出さずに止まる。"""
import json, os, unicodedata
import openpyxl
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MC = 'https://www.soumu.go.jp/main_content/'
num = lambda v: 0 if v in (None, '-') else int(v)
key = lambda v: ''.join(unicodedata.normalize('NFKC', str(v or '')).split())


def table(n):
    rows = list(openpyxl.load_workbook(f'{R}/data/raw/ken/{n}.xlsx', data_only=True).worksheets[0].iter_rows(values_only=True))
    return rows, {key(r[0]): r for r in rows if key(r[0])}


def col(rows, label, width, at):
    """見出しの文字で、列のまとまりの位置を探す。width 列で1まとまり、at はその中の位置"""
    i = [i for r in rows[:5] for i, c in enumerate(r) if key(c) == key(label)]
    assert len(i) == 1, (label, i)
    return i[0] + at


srows, s = table('001056162')
crows, c = table('001056153')
# 借金: まとまりは11列。(A)前の年度末=0、(F)年度末=8。貯金: まとまりは12列。(A)=0、(F)=5
C = dict(shakkin=(s, col(srows, '総計(1～30)', 11, 8)), shakkin_prev=(s, col(srows, '総計(1～30)', 11, 0)),
         tokubetsu=(s, col(srows, '24臨時財政対策債', 11, 8)),
         chokin=(c, col(crows, '合計(1～3)', 12, 5)), chokin_prev=(c, col(crows, '合計(1～3)', 12, 0)),
         zaisei=(c, col(crows, '1財政調整基金', 12, 5)), gensai=(c, col(crows, '2減債基金', 12, 5)), sonota=(c, col(crows, '3その他特定目的基金', 12, 5)))
with open(R + '/data/ken.json', encoding='utf-8') as f:
    ken = json.load(f)['prefs']
prefs = {p['name']: dict({k: num(t[p['name']][i]) for k, (t, i) in C.items()}, pop=p['pop']) for p in ken}
assert len(prefs) == 47
for k, (t, i) in C.items():
    total = sum(x[k] for x in prefs.values())
    assert total == num(t['合計'][i]), (k, total, t['合計'][i])
for n, x in prefs.items():
    assert x['chokin'] == x['zaisei'] + x['gensai'] + x['sonota'], n
all_ = {k: sum(x[k] for x in prefs.values()) for k in prefs['北海道']}
with open(R + '/data/kashi.json', 'w', encoding='utf-8', newline='\n') as f:
    json.dump(dict(year='2024年度', source=dict(page='https://www.soumu.go.jp/iken/zaisei/r06_todohuken.html', shakkin=MC + '001056162.xlsx', chokin=MC + '001056153.xlsx'), all=all_, prefs=prefs), f, ensure_ascii=False, indent=1)
print(all_)
