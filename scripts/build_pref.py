"""全国市民オンブズマン連絡会議の調査PDFから、47都道府県議会の公開度と執行率を data/prefs.json にする。"""
import json, os, re, pdfplumber
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = 'https://www.ombudsman.jp/taikai/260911-2.pdf'
d = pdfplumber.open(os.path.join(R, 'data', 'raw', 'ombuds', 'rank2026.pdf'))
P = {}
for ln in (d.pages[8].extract_text() or '').split('\n'):
    m = re.match(r'^(\d+)\s+(\S+[都道府県])\s+([\d ]+)$', ln.strip())
    if not m:
        continue
    v = [int(x) for x in m.group(3).split()]
    assert len(v) == 13 and sum(v[:12]) == v[12], ln
    P[m.group(2)] = dict(name=m.group(2), rank=int(m.group(1)), score=v[12], receipt_net=v[0], detail=v[:12])
assert len(P) == 47, len(P)
for ln in (d.pages[19].extract_text() or '').split('\n'):
    t = ln.replace(',', '').split()
    if len(t) >= 5 and t[0] in P and t[1].isdigit():
        inc, sp, rest = map(int, t[1:4])
        assert inc - sp == rest, ln
        P[t[0]]['fy2024'] = dict(income=inc, spent=sp, rest=rest)
        if len(t) >= 9 and t[5].isdigit() and int(t[5]) > 0:
            inc, sp, rest = map(int, t[5:8])
            assert inc - sp == rest, ln
            P[t[0]]['fy2025'] = dict(income=inc, spent=sp, rest=rest)
o = dict(source=SRC, source_name='全国市民オンブズマン連絡会議「政務活動費 情報公開度ランキング」(2026年9月)', columns=[
    '領収書のネット公開', '原本提出', '個人名の公開', '閲覧の請求要否', '会計帳簿 提出義務', '会計帳簿 ネット公開',
    '活動報告書 作成義務', '活動報告書 ネット公開', '視察報告書 作成義務', '視察報告書 ネット公開', 'マニュアル作成', 'マニュアル ネット公開'],
    prefs=list(P.values()))
json.dump(o, open(os.path.join(R, 'data', 'prefs.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(len(P), 'fy2024', sum('fy2024' in p for p in P.values()), 'fy2025', sum('fy2025' in p for p in P.values()), P['福岡県'])
