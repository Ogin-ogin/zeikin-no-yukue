"""大阪府議会の「質問予定概要」(PDF)から、質問日と項目の題名だけを取り出して data/raw/giin/osaka/pdf.json に置く。
表の罫線を読むために pdfplumber が要る(pip install pdfplumber)。使い方: python -X utf8 scripts/build_osaka_pdf.py"""
import glob, json, os, re, unicodedata
from concurrent.futures import ProcessPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = R + '/data/raw/giin/osaka/'
# ①②は、題名の番号「1」「2」とまざらないように <1><2> にしておく
nk = lambda s: unicodedata.normalize('NFKC', re.sub(r'[①-⑳]', lambda m: f'<{ord(m[0]) - 0x245F}>', s or ''))


def one(p):
    import pdfplumber
    with pdfplumber.open(p) as d:
        tx, cut, edge = '', [], None
        for pg in d.pages:
            tx += (pg.extract_text() or '') + '\n'
            top = 0
            for tb in pg.find_tables():
                for rw, row in zip(tb.rows, tb.extract()):
                    j = [re.sub(r'\s', '', nk(c)) for c in row]
                    if edge is None and '内容' in j and any(c.startswith('項目') for c in j):
                        edge, top = rw.cells[j.index('内容')][0], rw.bbox[3]
            # 罫線の引き方によって表から消える項目があるので、「内容」の列より左の文字を別に読む
            if edge:
                w = pg.crop((0, top, edge, pg.height), strict=False).extract_text() or ''
                cut += nk(w).split('\n')
    flat = re.sub(r'\s+', '', nk(tx))
    m = re.search(r'質問日:?(?:令和|R)?(\d+|元)年(\d+)月(\d+)日', flat)
    date = None
    if m:
        y = int(m[1]) if m[1] != '元' else 1
        date = f'{y if y > 100 else 2018 + y}-{int(m[2]):02d}-{int(m[3]):02d}'
    who = re.search(r'質問者:?(?:大阪府議会議員)?(.{2,12}?)(?:大阪府議会議員|質問予定概要)', flat)
    return os.path.basename(p)[:-4], dict(date=date, who=who[1] if who else None, lines=[x for x in cut if x.strip()])


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as x:
        o = dict(x.map(one, sorted(glob.glob(W + 'p*.pdf')), chunksize=8))
    with open(W + 'pdf.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    print(len(o), '日付なし', sum(not v['date'] for v in o.values()), '項目なし', sum(not v['lines'] for v in o.values()))
