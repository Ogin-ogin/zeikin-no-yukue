"""「お金をかけて、よくなった?」のページで使う数字を data/seika.json にまとめる。

data/manual/seika.json の定義のうち、from があるものは data/raw/seika/ の公式の表から読み取る。
表は総務省統計局「日本統計年鑑」(y番号.xlsx)、「日本の統計」(n26番号.xlsx)、厚生労働省(sai.xlsx)、農林水産省(jikyu.xls)。
"""
import json, os, re, warnings
import openpyxl
import xlrd

warnings.filterwarnings('ignore')
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = R + '/data/raw/seika/'
YEAR = re.compile(r'(?<!\d)(19|20)\d\d(?!\d)')
ERA = {'昭和': 1925, '平成': 1988, '令和': 2018}


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def table(f, col, scale=1, since=0):
    """先頭の3マスに年があり、col の列が数字の行を集める。同じ年は最初の行(総数の区分)を使う。"""
    ws = openpyxl.load_workbook(f'{RAW}{f}.xlsx', data_only=True, read_only=True).worksheets[0]
    out, era = {}, None
    for r in ws.iter_rows(values_only=True):
        cells = [re.sub(r'\s', '', str(v)) if v is not None else '' for v in r]
        head = cells[:3]
        y = next((int(m[0]) for c in head for m in [YEAR.search(c)] if m), None)
        if y is None:  # 西暦の列がない表は「令和2年」「3」のように書かれている
            h = ''.join(head)
            m = re.match(r'(昭和|平成|令和)(元|\d+)', h)
            if m:
                era = ERA[m[1]]
                y = era + (1 if m[2] == '元' else int(m[2]))
            elif era and re.fullmatch(r'\d{1,2}年?', h.replace('年度', '')):
                y = era + int(re.match(r'\d+', h)[0])
        if y and y >= since and y not in out and len(r) > col and num(r[col]):
            out[y] = round(r[col] * scale, 2)
    return sorted([y, int(v) if v == int(v) else v] for y, v in out.items())


def saitei(f):
    ws = openpyxl.load_workbook(RAW + f, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    head = next(r for r in rows if r and '平成14年度' in map(str, r))
    body = next(r for r in rows if r and str(r[0]).startswith('全国加重平均'))
    out = []
    for j, h in enumerate(head):
        m = re.match(r'(平成|令和)(元|[\d０-９]+)年度', str(h))
        if m:
            y = ERA[m[1]] + (1 if m[2] == '元' else int(m[2]))
            v = next((x for x in body[j:j + 2] if num(x)), None)
            if v:
                out.append([y, round(v)])
    return out


def jikyu(f):
    row = xlrd.open_workbook(RAW + f).sheet_by_index(0).row_values(39)
    assert '供給熱量' in row[0] or '供給熱量' in ''.join(map(str, row[:3]))
    vals = [v for v in row if num(v)]
    assert len(vals) == 61, len(vals)  # 1965〜2025年度
    return [[1965 + i, round(v)] for i, v in enumerate(vals)]


def main():
    D = json.load(open(R + '/data/manual/seika.json', encoding='utf-8'))
    out = {}
    for k, s in D['series'].items():
        s = dict(s)
        fr = s.pop('from', None)
        if fr:
            kind = fr.pop('kind', None)
            s['points'] = {'saitei': saitei, 'jikyu': jikyu}[kind](fr['f']) if kind else table(**fr)
        p = s['points']
        assert len(p) >= 2 and [y for y, _ in p] == sorted({y for y, _ in p}), (k, p)
        s['src'] = D['sources'][s['src']]
        out[k] = s
    sv = {k: {**v, 'src': D['sources'][v['src']]} for k, v in D['surveys'].items()}
    with open(R + '/data/seika.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(series=out, surveys=sv, topics=D['topics']), f, ensure_ascii=False, separators=(',', ':'))
    return out


if __name__ == '__main__':
    for k, s in main().items():
        print(k, len(s['points']), s['points'][:2], s['points'][-2:])
