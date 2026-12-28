"""「お金をかけて、よくなった?」のグラフと一言。数字は data/seika.json(scripts/build_seika.py が作る)。"""
from html import escape


def fv(v, unit):
    """686173人 → 「68.6万人」。表では丸めない。"""
    if v >= 10**8:
        c, r = divmod(round(v / 10**4), 10**4)
        return f'{c}億{r:,}万{unit}'
    if v >= 10**4:
        m = v / 10**4
        return (f'{m:,.0f}' if m >= 100 else f'{m:.1f}'.removesuffix('.0')) + f'万{unit}'
    if isinstance(v, float) and v >= 1000:
        v = round(v)
    return f'{v:,}{unit}'


def yl(s, y):
    return f'{y}年度' if s.get('nendo') else f'{y}年'


def bun(s):
    """いちばん新しい数と、10年くらい前の数をくらべた一言。良い悪いは言わない。"""
    p, u = s['points'], s['unit']
    ly, lv = p[-1]
    by, bv = ([q for q in p[:-1] if q[0] <= ly - 10] or p[:1])[-1]
    if s.get('vol'):
        return f'いちばん新しい{yl(s, ly)}は{fv(lv, u)}です。年によって大きく変わります。'
    if abs(lv - bv) < (1 if u == '%' else abs(bv) * .02):
        t = f'{yl(s, by)}は{fv(bv, u)}、{yl(s, ly)}は{fv(lv, u)}で、あまり変わっていません。'
    else:
        rate = s.get('rate') or u in ('%', '点', '円')
        verb = ('上がりました' if lv > bv else '下がりました') if rate else ('増えました' if lv > bv else '減りました')
        t = f'{yl(s, by)}の{fv(bv, u)}から、{yl(s, ly)}は{fv(lv, u)}に{verb}。'
    return t + (s['note'] if s.get('warn') else '')


def table(s):
    u = s['unit']
    return ('<details class="gt"><summary>数字を表で見る</summary><table><tbody>'
            + ''.join(f'<tr><th>{yl(s, y)}</th><td>{v:,}{u}</td></tr>' for y, v in reversed(s['points'])) + '</tbody></table></details>')


def graph(s):
    """0から始まる折れ線。点が4つまでなら None(横棒で出す)。"""
    p, u = s['points'], s['unit']
    if len(p) <= 4:
        return None
    goal = s.get('goal')
    top = max([v for _, v in p] + ([goal[0]] if goal else [])) * 1.15
    x = lambda y: (y - p[0][0]) / (p[-1][0] - p[0][0]) * 100
    h = lambda v: v / top * 100
    line = ' '.join(f'{x(y):.2f},{100 - h(v):.2f}' for y, v in p)
    last = len(p) - 1
    mi = max(range(len(p)), key=lambda i: p[i][1])
    show = {0, last} | ({mi} if 20 < x(p[mi][0]) < 80 else set())
    dots = ''.join(f'<b class="{"end" if i in (0, last) else ""}" style="left:{x(y):.2f}%;bottom:{h(v):.2f}%" title="{yl(s, y)}: {v:,}{u}"></b>' for i, (y, v) in enumerate(p))
    labs = ''.join(f'<span class="lb{" l" if x(p[i][0]) < 12 else " r" if x(p[i][0]) > 88 else ""}" style="left:{x(p[i][0]):.2f}%;bottom:{h(max(v for _, v in p[max(i - 1, 0):i + 2]) if i in (0, last) else p[i][1]):.2f}%">{fv(p[i][1], u)}</span>' for i in sorted(show))
    gl = f'<line class="gl" x1="0" x2="100" y1="{100 - h(goal[0]):.2f}" y2="{100 - h(goal[0]):.2f}"/>' if goal else ''
    gt = f'<span class="glb" style="bottom:{h(goal[0]):.2f}%">{escape(goal[1])} {fv(goal[0], u)}</span>' if goal else ''
    mid = p[0][0] + (p[-1][0] - p[0][0]) // 2
    xax = f'<span style="left:0">{yl(s, p[0][0])}</span>' + (f'<span class="c" style="left:{x(mid):.2f}%">{yl(s, mid)}</span>' if p[-1][0] - p[0][0] >= 8 else '') + f'<span class="r">{yl(s, p[-1][0])}</span>'
    return (f'<figure class="gr{" many" if len(p) > 15 else ""}" role="img" aria-label="{escape(s["name"] + "のグラフ。" + bun(s))}"><div class="plot">'
            f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><polygon class="ar" points="0,100 {line} 100,100"/>{gl}<polyline class="ln" points="{line}"/></svg>'
            f'{gt}{dots}{labs}<i>0</i></div><div class="gx" aria-hidden="true">{xax}</div></figure>')
