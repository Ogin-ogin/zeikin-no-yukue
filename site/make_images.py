"""共有したときに出る画像(1200x630)を site/img に作る。文字は Zen Maru Gothic(OFL)。手元で1回動かせばよい。
使い方: python -X utf8 site/make_images.py <ZenMaruGothic-*.ttf のあるフォルダ>"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = R + '/site/img'
os.makedirs(O, exist_ok=True)
FB, FR = (f'{sys.argv[1]}/{n}.ttf' for n in ('Bold', 'Medium'))
INK, SUB, MARK, BG = '#2d4336', '#5a6e61', '#ffd257', '#dcf2fb'
f = lambda s, b=True: ImageFont.truetype(FB if b else FR, s)


def base():
    im = Image.new('RGB', (1200, 630), BG)
    d = ImageDraw.Draw(im)
    d.ellipse((1010, 40, 1130, 160), fill=MARK)
    d.ellipse((-300, 470, 700, 900), fill='#a3d9ab')
    d.ellipse((400, 500, 1500, 1000), fill='#c4e8c9')
    d.text((70, 545), 'ぜいきんのゆくえ', font=f(34), fill=INK)
    return im, d


def fit(d, s, size, w):
    while d.textlength(s, font=f(size)) > w:
        size -= 2
    return f(size)


def simple(name, lines, sub):
    im, d = base()
    y = 110
    for ln in lines:
        ft = fit(d, ln, 84, 1060)
        d.rounded_rectangle((62, y + 76, 78 + d.textlength(ln, font=ft), y + 108), 16, fill='#fff')
        d.text((70, y), ln, font=ft, fill=INK)
        y += 128
    d.text((70, y + 20), sub, font=fit(d, sub, 38, 1060), fill=SUB)
    im.save(f'{O}/{name}', optimize=True)


def receipt(name, head, when, rows, total):
    im, d = base()
    x0, x1, y1 = 560, 1140, 590
    d.rounded_rectangle((x0, 40, x1, y1 - 12), 30, fill='#fff')
    d.rectangle((x0, y1 - 50, x1, y1 - 12), fill='#fff')
    for x in range(x0, x1 - 1, 29):
        d.ellipse((x + 1, y1 - 26, x + 28, y1 + 1), fill='#fff')
    d.text((70, 130), when, font=f(32, False), fill=SUB)
    y = 185
    for ln in head:
        d.text((70, y), ln, font=fit(d, ln, 62, 460), fill=INK)
        y += 84
    y = 90
    for k, v in rows:
        d.text((x0 + 36, y), k, font=fit(d, k, 30, 250), fill=INK)
        d.text((x1 - 36, y), v, font=f(30), fill=INK, anchor='ra')
        y += 70
    for x in range(x0 + 36, x1 - 36, 18):
        d.line((x, y + 14, x + 10, y + 14), fill='#a3d9ab', width=3)
    d.text((x0 + 36, y + 50), '合計', font=f(36), fill=INK)
    d.text((x1 - 36, y + 100), total, font=fit(d, total, 58, 500), fill=INK, anchor='ra')
    im.save(f'{O}/{name}', optimize=True)


T = json.load(open(R + '/data/trips.json', encoding='utf-8'))
S = sum(t['total'] or 0 for t in T)
simple('og.png', ['「どうせ変わらない」を、', 'たしかめに行こう。'], '47都道府県と国の、お金と選挙が1分でわかる')
simple('og-quiz.png', ['6問でわかる、', '税金と1票'], '1分のクイズ。知らなくて当たり前の問題です')
simple('og-koe.png', ['中学生のお願いに、', '議会が賛成した。'], '声が議会を動かしたこと')
simple('og-tohyo.png', ['2027年4月11日(日)', '議会の議員をえらぶ日'], '41の道府県で選挙。前回の投票率は41.85%。18歳から')
receipt('og-kaigai.png', ['福岡県議会', '海外活動', '23回分'], '2023年8月〜2026年4月', [(n, f'{sum(t[k] or 0 for t in T) * 1000:,}円') for k, n in (('giin', '議員の旅費'), ('staff', '職員の旅費'), ('itaku', '委託費'))], f'{S * 1000:,}円')
for t in T:
    dest = t['dest'].replace('(', '|(').split('|')
    if len(dest) == 1 and len(t['dest']) > 7:
        dest = [x for x in t['dest'].replace('・', '・|').split('|')]
    if t['total']:
        receipt(f't-{t["id"]}.png', dest[:3] + ['訪問'], t['start'].replace('-', '.'), [(n, f'{t[k] * 1000:,}円') for k, n in (('giin', '議員の旅費'), ('staff', '職員の旅費'), ('itaku', '委託費'))], f'{t["total"] * 1000:,}円')
    else:
        receipt(f't-{t["id"]}.png', dest[:3] + ['訪問'], t['start'].replace('-', '.'), [('経費', '議会の資料に金額なし')], '―')
print(len(os.listdir(O)))
