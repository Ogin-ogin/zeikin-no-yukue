"""2027年4月25日に選挙がある市区町村を data/shi.json にする。
任期が3月30日までの所は、2月に選挙をすることができる(特例法の対象から外れる)ので hayai に入れて印をつける。
元の表は総務省「任期満了年月日(2025年11月1日現在)」(data/raw/ken/001048082.xlsx)。使い方: python -X utf8 scripts/build_shi.py  (要 openpyxl)
任期が2027年3月1日から5月31日に終わる長と議会が対象(特例法。指定都市は4月11日なので除く)。表より後の辞職や解散は data/manual/shi_henka.json で直す。"""
import datetime as D
import json, os, unicodedata
import openpyxl
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEI = '札幌市 仙台市 さいたま市 千葉市 横浜市 川崎市 相模原市 新潟市 静岡市 浜松市 名古屋市 京都市 大阪市 堺市 神戸市 岡山市 広島市 北九州市 福岡市 熊本市'.split()
A, B, H = D.datetime(2027, 3, 1), D.datetime(2027, 5, 31), D.datetime(2027, 3, 30)
HENKA = json.load(open(R + '/data/manual/shi_henka.json', encoding='utf-8'))
NOZOKU = {(x['ken'], x['name'], x['cho_gikai']) for x in HENKA['nozoku']}
MIKAKUTEI = {(x['ken'], x['name']) for x in HENKA['mikakutei']}
wb = openpyxl.load_workbook(R + '/data/raw/ken/001048082.xlsx', data_only=True)
kens, out, hayai, n = [r[0] for r in wb.worksheets[0].iter_rows(min_row=3, values_only=True) if r[0]], {}, {}, 0
assert len(kens) == 47
for ws in wb.worksheets[1:]:
    for r in ws.iter_rows(min_row=3, values_only=True):
        if not r[1]:
            continue
        ken, name = r[0].strip(), unicodedata.normalize('NFC', r[1].strip())
        assert ken in kens, ken
        n += 1
        if name in SEI:
            continue
        cho, gikai = (isinstance(v, D.datetime) and A <= v <= B for v in (r[9], r[10]))
        cho, gikai = cho and (ken, name, '長') not in NOZOKU, gikai and (ken, name, '議会') not in NOZOKU
        if cho or gikai:
            out.setdefault(ken, []).append([name, int(cho), int(gikai)])
            if (ken, name) in MIKAKUTEI or any(ok and v <= H for ok, v in ((cho, r[9]), (gikai, r[10]))):
                hayai.setdefault(ken, []).append(name)
assert 1700 <= n <= 1750, n
betsu = {}
for x in HENKA['nozoku']:
    if x['hi']:
        betsu.setdefault(x['ken'], []).append([x['name'], x['cho_gikai'], x['hi'], x['url']])
with open(R + '/data/shi.json', 'w', encoding='utf-8', newline='\n') as f:
    json.dump(dict(asof='2025-11-01', source='https://www.soumu.go.jp/main_content/001048082.xlsx', all=n, prefs=out, hayai=hayai, betsu=betsu), f, ensure_ascii=False, separators=(',', ':'))
print(n, 'のうち', sum(map(len, out.values())), '市区町村。長', sum(x[1] for v in out.values() for x in v), '議会', sum(x[2] for v in out.values() for x in v))
for k in ('東京都', '福岡県'):
    print(k, out.get(k, [])[:8])
