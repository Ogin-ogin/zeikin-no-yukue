"""47都道府県の「使い道・選挙・議会」を data/ken.json にする。元の表は data/raw/ken/ に置く(総務省・各県のExcelとPDF)。
使い方: python -X utf8 scripts/build_ken.py   (要 openpyxl, pypdfium2)
合計が元の表と合わないときは、書き出さずに止まる。"""
import json, os, re
import openpyxl
import pypdfium2
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = R + '/data/raw/ken/'
SL = 'hokkaido aomori iwate miyagi akita yamagata fukushima ibaraki tochigi gunma saitama chiba tokyo kanagawa niigata toyama ishikawa fukui yamanashi nagano gifu shizuoka aichi mie shiga kyoto osaka hyogo nara wakayama tottori shimane okayama hiroshima yamaguchi tokushima kagawa ehime kochi fukuoka saga nagasaki kumamoto oita miyazaki kagoshima okinawa'.split()
# 議会の公式ページ(2026年12月24日に開いて確かめたもの)
URL = '''https://www.gikai.pref.hokkaido.lg.jp/ https://www.pref.aomori.lg.jp/kensei/gikai/index.html https://www.pref.iwate.jp/gikai/index.html https://www.pref.miyagi.jp/site/kengikai/ https://pref.akita.gsl-service.net/ https://www.pref.yamagata.jp/kensei/assembly/index.html https://www.pref.fukushima.lg.jp/site/gikai/ https://www.pref.ibaraki.jp/gikai/ https://www.pref.tochigi.lg.jp/kengikai/index.html https://www.pref.gunma.jp/site/gikai/
https://www.pref.saitama.lg.jp/s-gikai/index.html https://www.pref.chiba.lg.jp/gikai/index.html https://www.gikai.metro.tokyo.lg.jp/ https://www.pref.kanagawa.jp/gikai/index.html https://www.pref.niigata.lg.jp/site/gikai/ https://www.pref.toyama.jp/0100/gikai/index.html https://www.pref.ishikawa.lg.jp/gikai/index.html https://www.pref.fukui.lg.jp/gikai/ https://www.pref.yamanashi.jp/gikaisom/index.html https://www.pref.nagano.lg.jp/gikai/chosa/index.html
https://www.pref.gifu.lg.jp/site/gikai/ https://www.pref.shizuoka.jp/kensei/kengikai/index.html https://www.pref.aichi.jp/site/gikai/ https://www.pref.mie.lg.jp/KENGIKAI/index.shtm https://www.shigaken-gikai.jp/ https://www.pref.kyoto.jp/gikai/ https://www.pref.osaka.lg.jp/gikai/ https://web.pref.hyogo.lg.jp/gikai/index.html https://www.pref.nara.lg.jp/n161/1690.html https://www.pref.wakayama.lg.jp/prefg/200100/www/index.html
https://www.pref.tottori.lg.jp/gikai/ https://www.pref.shimane.lg.jp/gikai/ https://www.pref.okayama.lg.jp/site/gikai/ https://www.pref.hiroshima.lg.jp/site/gikai/ https://www.pref.yamaguchi.lg.jp/site/gikai/ https://www.pref.tokushima.lg.jp/gikai/ https://www.pref.kagawa.lg.jp/gikai/index.html https://www.pref.ehime.jp/site/gikai/ https://gikai.pref.kochi.lg.jp/ https://www.gikai.pref.fukuoka.lg.jp/
https://www.pref.saga.lg.jp/gikai/ https://www.pref.nagasaki.jp/gikai/ https://www.pref.kumamoto.jp/site/gikai/ https://www.pref.oita.jp/site/gikai/ https://www.pref.miyazaki.lg.jp/gikai/index.html https://www.pref.kagoshima.jp/gikai/index.html https://www.pref.okinawa.lg.jp/kensei/gikai/index.html'''.split()
MC = 'https://www.soumu.go.jp/main_content/'
SRC = dict(money=MC + '001056128.xlsx', pop=MC + '001083787.xlsx', popk=MC + '001023712.xlsx', vote=MC + '000876500.xlsx', muto=MC + '000874422.xlsx', seats='https://www.pref.hiroshima.lg.jp/uploaded/attachment/641170.pdf', law=MC + '001101652.pdf')
# 統一地方選挙ではない6都県。投票日、投票率、次の時期の目安(4年の任期から)、元の資料
OTHER = {
    '岩手県': ('2023-09-03', 56.08, '2027年9月ごろ', 'https://www.pref.iwate.jp/iinkai/senkyo/kekka/1074328.html', '岩手県選挙管理委員会'),
    '宮城県': ('2023-10-22', None, '2027年10月から11月ごろ', 'https://www.pref.miyagi.jp/site/miyagi-senkyo-kekka/r5kengikekka.html', '宮城県選挙管理委員会'),
    '福島県': ('2023-11-12', 40.73, '2027年11月ごろ', 'https://www.pref.fukushima.lg.jp/sec/62010a/touhyouritu-kengi.html', '福島県選挙管理委員会'),
    '茨城県': ('2026-12-13', 39.69, '2030年12月ごろ', 'https://www.pref.ibaraki.jp/somu/shichoson/senkyo/senkan/r8kengisen/documents/e_tohyo_k_51_1.pdf', '茨城県選挙管理委員会(投票結果速報)'),
    '東京都': ('2025-06-22', 47.59, '2029年6月から7月ごろ', 'https://www.senkyo.metro.tokyo.lg.jp/documents/d/senkyo/r7togisenn_nendaibetsu_outline', '東京都選挙管理委員会'),
    '沖縄県': ('2024-06-16', 45.26, '2028年6月ごろ', 'https://www.city.urasoe.lg.jp/doc/609e77be3d59ae2434bfe1fb/file_contents/20240616kenngikai.pdf', '浦添市選挙管理委員会(県全体の表)')}
# 使い道の列。交付金(95〜105列)は、県が集めて市町村へ渡す税
CAT = [('kyoiku', 56), ('fukushi', 13), ('shoko', 38), ('doboku', 42), ('kenko', 19), ('keisatsu', 54), ('norin', 32), ('somu', 3), ('shakkin', 90), ('saigai', 68), ('shigoto', 27), ('gikai', 2), ('shobo', 55)]


def rows(n, sheet=0):
    return list(openpyxl.load_workbook(W + n, data_only=True).worksheets[sheet].iter_rows(values_only=True))


num = lambda v: 0 if v in (None, '-') else int(v)
mon = {str(r[0]).replace('\u3000', '').strip(): r for r in rows('001056128.xlsx') if r[0]}
pop = {r[1]: r[4] for r in rows('001083787.xlsx') if r[1]}  # 2026年1月1日。2025年度の国のお金を1人あたりにするとき
popk = {r[1]: r[4] for r in rows('001023712.xlsx') if r[1]}  # 2025年1月1日。県の2024年度の決算を1人あたりにするとき
v1, v2 = ({r[1]: r for r in rows('000876500.xlsx', i)[5:54] if isinstance(r[0], int)} for i in (2, 3))
mu = {r[1]: r for r in rows('000874422.xlsx')[3:50] if isinstance(r[0], int)}
seat = {}
for l in pypdfium2.PdfDocument(W + '641170.pdf')[0].get_textpage().get_text_range().splitlines():
    m = re.match(r'(\S+?[都道府県])(?:（※２）)? [RH][\d.]+ [\d,]+ \d+ (\d+) ', l)
    if m:
        seat[m[1]] = int(m[2])
names = [n for n in mon if n in pop and n != '合計']
assert len(names) == len(SL) == len(URL) == len(seat) == 47, (len(names), len(SL), len(URL), len(seat))
assert sum(seat.values()) == 2662

mi = [r for r in rows('tohyok_ken.xlsx') if r[1] and str(r[1]).replace('\u3000', '').replace(' ', '') in ('県計', '合計', '県合計', '宮城県計', '計', '県\u3000計')]
if not mi:
    mi = [r for r in rows('tohyok_ken.xlsx') if any('計' in str(c) for c in r[:3] if c)][-1:]
print('宮城県の計の行', mi[-1])
miyagi = round(mi[-1][8] / mi[-1][5] * 100, 2)


def money(r):
    c = {k: num(r[i]) for k, i in CAT}
    c['shichoson'] = sum(num(r[i]) for i in range(95, 106))
    c['hoka'] = num(r[91]) + num(r[94])
    assert abs(sum(c.values()) - r[1]) <= 25, (r[0], sum(c.values()), r[1])  # 千円未満の四捨五入ぶん
    return c


out = []
for n, s, u in zip(names, SL, URL):
    p = dict(name=n, slug=s, pop=popk[n], total=mon[n][1], money=money(mon[n]), seats=seat[n], url=u)
    if n in OTHER:
        d, t, nx, su, sn = OTHER[n]
        p |= dict(last=d, turnout=t or miyagi, next=None, next_text=nx, vote_url=su, vote_name=sn, uncontested=None)
    else:
        a, b, m = v1[n], v2[n], mu[n]
        assert abs(a[7] / a[4] * 100 - b[4]) < .01, n
        assert m[2] + m[4] == m[6] and m[3] + m[5] == m[7], m
        p |= dict(last='2023-04-09', turnout=round(b[4], 2), next='2027-04-11', next_text='2027年4月11日(日)', vote_url=SRC['vote'], vote_name='総務省 統一地方選挙の結果', uncontested=dict(seats=m[5], of=m[7], districts=m[4], of_districts=m[6]))
    out.append(p)
tot = dict(total=mon['合計'][1], money=money(mon['合計']), pop=pop['合計'])
assert abs(sum(p['total'] for p in out) - tot['total']) < 100 and sum(p['pop'] for p in out) == popk['合計']
for k in tot['money']:
    assert abs(sum(p['money'][k] for p in out) - tot['money'][k]) < 100, k
un = [p['uncontested'] for p in out if p['uncontested']]
tot |= dict(turnout=41.85, uncontested_seats=sum(x['seats'] for x in un), of=sum(x['of'] for x in un))
json.dump(dict(year='2024年度', unit='money と total は千円', source=SRC, all=tot, prefs=out), open(R + '/data/ken.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(tot)
for p in out:
    print(p['name'], p['total'], p['turnout'], p['next_text'], p['seats'], p['uncontested'])
