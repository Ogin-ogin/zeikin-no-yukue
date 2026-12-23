"""サイトで使う文字だけを Zen Maru Gothic(OFL)から取り出し、site/font/ に置く。
使い方: python -X utf8 site/make_font.py <ZenMaruGothic-*.ttf のあるフォルダ>  (要 fonttools, brotli)
新しい漢字が増えてもサイトは動く(その字だけ端末の丸ゴシックなどで出る)。"""
import glob, html, os, sys
from fontTools import subset
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
chars = set(map(chr, range(0x20, 0x7f))) | set(map(chr, range(0x3041, 0x30ff)))
for p in glob.glob(R + '/docs/**/*.html', recursive=True) + [R + '/site/app.js'] + [R + f'/docs/data/{n}.json' for n in ('questions', 'kimatta', 'iinkai', 'members')]:
    with open(p, encoding='utf-8') as f:
        chars |= set(html.unescape(f.read()))
os.makedirs(R + '/site/font', exist_ok=True)
for src, out in (('Medium', 'maru-500'), ('Bold', 'maru-700')):
    o = subset.Options(flavor='woff2', layout_features=['kern', 'palt', 'liga'], hinting=False)
    f = subset.load_font(f'{sys.argv[1]}/{src}.ttf', o)
    s = subset.Subsetter(o)
    s.populate(text=''.join(chars))
    s.subset(f)
    p = f'{R}/site/font/{out}.woff2'
    subset.save_font(f, p, o)
    print(out, os.path.getsize(p) // 1024, 'KB', len(chars), '字')
