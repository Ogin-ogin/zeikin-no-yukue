"""開示請求で受け取った資料を、確かめてから「みんなの資料」に足す。

    python -X utf8 scripts/add_shiryo.py meta.json 文書1.pdf 文書2.jpg          確かめるだけ(何も足さない)
    python -X utf8 scripts/add_shiryo.py meta.json 文書1.pdf 文書2.jpg --checked  目で確かめたあとに足す

meta.json: pref(都道府県のローマ字。国は kuni), org, title, request(請求した文), requested, decided(YYYY-MM-DD),
result(全部見られた/一部が黒塗り/見られなかった/文書がなかった), redacted(黒塗りの理由), easy(分かったこと), by(任意の呼び名)

送られたファイルは信頼しない。中のプログラムは動かさず、文字を読み、作者名などの付随情報を消して作り直す。
黒塗りの下に文字が残っていないかは、書き出した文字(data/raw/shiryo/<id>/)を目で確かめる。
"""
import json, re, sys, unicodedata
from datetime import date
from pathlib import Path

R = Path(__file__).resolve().parents[1]
RESULTS = ('全部見られた', '一部が黒塗り', '見られなかった', '文書がなかった')
MAX = 20 * 1024 * 1024
# 個人情報らしい文字。当たったら人が確かめる(役所の代表番号なども当たる)
PRIVATE = {
    'メールアドレス': r'[\w.+-]+@[\w-]+\.[\w.]+',
    '電話番号': r'(?<![\d-])0\d{1,4}-\d{1,4}-\d{3,4}(?![\d-])',
    '携帯番号': r'(?<!\d)0[789]0\d{8}(?!\d)',
    '郵便番号': r'〒\s*\d{3}-?\d{4}',
    '口座': r'口座番号|普通預金|当座預金',
    '生年月日': r'生年月日',
    '個人番号': r'(?<!\d)\d{4}[ -]\d{4}[ -]\d{4}(?!\d)|マイナンバー|個人番号',
}


def scan(text):
    """個人情報らしいものを (種類, 見つかった文字) の一覧で返す。"""
    t = unicodedata.normalize('NFKC', text)
    return [(k, m.group(0)) for k, p in PRIVATE.items() for m in re.finditer(p, t)]


def clean(src, dst):
    """作者名・場所などの付随情報を消した写しを dst に作り、読み取れた文字を返す。"""
    ext = src.suffix.lower()
    if ext == '.pdf':
        from pypdf import PdfReader, PdfWriter
        r, w = PdfReader(src), PdfWriter()
        for page in r.pages:
            p = w.add_page(page)
            for k in ('/Annots', '/AA', '/Metadata', '/PieceInfo'):
                p.pop(k, None)
        w.metadata = None
        with open(dst, 'wb') as f:
            w.write(f)
        return '\n'.join(p.extract_text() or '' for p in PdfReader(dst).pages)
    if ext in ('.png', '.jpg', '.jpeg'):
        from PIL import Image, ImageOps
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert('RGB')
            out = Image.new('RGB', im.size)
            out.paste(im)
            out.save(dst)
        return ''
    if ext in ('.csv', '.txt'):
        t = src.read_bytes().decode('utf-8-sig')
        dst.write_text(t, encoding='utf-8', newline='\n')
        return t
    raise SystemExit(f'{src.name}: 受け付けるのは PDF, PNG, JPG, CSV, TXT だけ')


def check_meta(m, slugs):
    bad = [k for k in ('pref', 'org', 'title', 'request', 'requested', 'decided', 'result', 'easy') if not str(m.get(k, '')).strip()]
    if m.get('pref') and m['pref'] not in slugs | {'kuni'}:
        bad.append('pref')
    if m.get('result') and m['result'] not in RESULTS:
        bad.append('result')
    for k in ('requested', 'decided'):
        try:
            date.fromisoformat(m.get(k, ''))
        except ValueError:
            bad.append(k)
    return sorted(set(bad))


def main(argv):
    checked = '--checked' in argv
    args = [a for a in argv if a != '--checked']
    if not args:
        raise SystemExit(__doc__)
    meta = json.loads(Path(args[0]).read_text(encoding='utf-8-sig'))
    slugs = {p['slug'] for p in json.loads((R / 'data/ken.json').read_text(encoding='utf-8'))['prefs']}
    if bad := check_meta(meta, slugs):
        raise SystemExit('meta.json の足りない・まちがった項目: ' + ', '.join(bad))
    lib = json.loads((R / 'data/library.json').read_text(encoding='utf-8'))
    ident = f"{meta['pref']}-{meta['decided']}-{sum(x['pref'] == meta['pref'] for x in lib) + 1}"
    work = R / 'data/raw/shiryo' / ident
    work.mkdir(parents=True, exist_ok=True)
    found = [('説明文', *x) for x in scan('\n'.join(str(v) for v in meta.values()))]
    files = []
    for n, a in enumerate(args[1:], 1):
        src = Path(a)
        if src.stat().st_size > MAX:
            raise SystemExit(f'{src.name}: 20MBより大きい')
        name = f'{n}{src.suffix.lower()}'
        text = clean(src, work / name)
        (work / f'{n}.moji.txt').write_text(text, encoding='utf-8')
        found += [(name, *x) for x in scan(text)]
        if not text.strip():
            print(f'{name}: 文字が読めない(画像)。全部のページを目で確かめる')
        files.append(name)
    for f, k, v in found:
        print(f'確かめる: {f} に{k}らしい文字 「{v}」')
    if not checked:
        print(f'まだ足していません。{work} の写しと文字を目で確かめて、問題がなければ --checked を付けて動かす。')
        return
    out = R / 'data/shiryo' / ident
    out.mkdir(parents=True, exist_ok=True)
    for name in files:
        (out / name).write_bytes((work / name).read_bytes())
    keys = ('pref', 'org', 'title', 'request', 'requested', 'decided', 'result', 'redacted', 'easy', 'by')
    lib.append({'id': ident, **{k: str(meta.get(k, '')).strip() for k in keys}, 'files': files})
    (R / 'data/library.json').write_text(json.dumps(lib, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('足しました:', ident, '(python -X utf8 site/build.py で反映)')


if __name__ == '__main__':
    main(sys.argv[1:])
