"""都道府県の前の年度(2023年度)の使い道を data/ken.json に足す。build_ken.py のあとに実行。
使い方: python -I -X utf8 scripts/build_ken_prev.py  (元: https://www.soumu.go.jp/main_content/000994261.xlsx を data/raw/ken2023/ に置く)
2024年度の表と列の並びは同じ。交付金の列だけ1つ多い(95〜106列)。
"""
import json, os
import openpyxl

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = [('kyoiku', 56), ('fukushi', 13), ('shoko', 38), ('doboku', 42), ('kenko', 19), ('keisatsu', 54), ('norin', 32), ('somu', 3), ('shakkin', 90), ('saigai', 68), ('shigoto', 27), ('gikai', 2), ('shobo', 55)]
num = lambda v: 0 if v in (None, '-') else int(v)
rows = {str(r[0]).replace('\u3000', '').strip(): r for r in openpyxl.load_workbook(R + '/data/raw/ken2023/000994261.xlsx', data_only=True).worksheets[0].iter_rows(values_only=True) if r[0]}


def money(r):
    c = {k: num(r[i]) for k, i in CAT}
    c['shichoson'] = sum(num(r[i]) for i in range(95, 107))
    c['hoka'] = num(r[91]) + num(r[94])
    assert abs(sum(c.values()) - r[1]) <= 25, r[0]
    return dict(total=num(r[1]), money=c)


with open(R + '/data/ken.json', encoding='utf-8') as f:
    raw = f.read()
d = json.loads(raw)
for p in d['prefs']:
    p['prev'] = money(rows[p['name']])
d['all']['prev'] = money(rows['合計'])
d['source']['prev'] = 'https://www.soumu.go.jp/main_content/000994261.xlsx'
with open(R + '/data/ken.json', 'w', encoding='utf-8', newline='\n') as f:
    json.dump(d, f, ensure_ascii=False, indent=1 if '\n ' in raw else None)
for p in d['prefs']:
    x = {k: p['money'][k] - p['prev']['money'][k] for k in p['money']}
    a = sorted(x, key=lambda k: x[k])
    print(p['name'], round(p['prev']['total'] / 1e5), round(p['total'] / 1e5), a[-1], round(x[a[-1]] / 1e5), a[0], round(x[a[0]] / 1e5))
