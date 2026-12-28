"""データ(data/*.json)から静的サイト(docs/)を作る。外部ライブラリなし。
使い方: python -X utf8 site/build.py
表示の段階: v1=やさしいだけ / v23=ふつう以上 / v3=くわしいだけ。印のない文は全段階で出る。数字は全段階で同じ。
"""
import csv, hashlib, html, io, json, os, re, shutil, sys, unicodedata
from collections import Counter
from urllib.parse import quote

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(R, 'site')
OUT = os.path.join(R, 'docs')
SITE = 'ぜいきんのゆくえ'
BASE = os.environ.get('SITE_URL', 'https://zeikin-no-yukue-dun.vercel.app/')
HOST = BASE.split('/')[2]
OLDHOST = 'ogin-ogin.github.io'  # 前の置き場所。来た人は同じページの新しいアドレスへ移す
MOVE = f"<script>if(location.hostname==='{OLDHOST}')location.replace('{BASE}'+location.pathname.replace(/^\\/zeikin-no-yukue\\//,'')+location.search+location.hash)</script>"
# 見た人の数(Vercel Web Analytics)。本番のアドレスでだけ動かし、入れた言葉(?や#より後ろ)は送らない
COUNT = f"""<script>if(location.hostname==='{HOST}'){{window.va=function(){{(window.vaq=window.vaq||[]).push(arguments)}};va('beforeSend',function(e){{return Object.assign({{}},e,{{url:e.url.split(/[?#]/)[0]}})}});var s=document.createElement('script');s.defer=true;s.src='/_vercel/insights/script.js';document.head.appendChild(s)}}</script>"""
REPO = 'https://github.com/Ogin-ogin/zeikin-no-yukue'
GIKAI = 'https://www.gikai.pref.fukuoka.lg.jp'
sys.path.insert(0, S)
from art import ACT, FOOTART, HERO, LOGO, SPOT, WART
from topics import ALSO, TREE
from seika import bun, fv, table, yl, graph as sgraph
from content import *  # noqa: F401,F403  文章はここに分けてある


def load(n, default=None):
    p = os.path.join(R, 'data', n)
    if default is not None and not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)


M, Q, T, SM, PF, RS = (load(n) for n in ('members.json', 'questions.json', 'trips.json', 'seimu.json', 'prefs.json', 'rs_summary.json'))
UP = load('updates.json', {'checked': None, 'items': []})
# 人が確かめて status を「公開」にした要約だけを使う
# 福岡県のほかに、議員の名簿と質問を集めた議会
# 道府県を足すときは data/giin/<slug>.json を置くだけ(作り方は scripts/pref/README.md)
for _n in sorted(os.listdir(os.path.join(R, 'data', 'giin'))):
    _s = _n[:-5]
    if _n.endswith('.json') and _s not in GIKAIS:
        _m = load('giin/' + _n).get('meta')
        if _m:
            GIKAIS[_s] = _m
GK = {s: load(f'giin/{s}.json') for s in GIKAIS if s != 'fukuoka'}
AI = {}
for _n in sorted(os.listdir(os.path.join(R, 'data', 'pending'))) if os.path.isdir(os.path.join(R, 'data', 'pending')) else []:
    _o = load('pending/' + _n) if _n.endswith('.json') else {}
    if _o.get('status') == '公開':
        AI[_o['url']] = _o['result']['easy']
M.sort(key=lambda m: m['kana'])
MB = {m['id']: m for m in M}
e = lambda s: html.escape(str(s), quote=True)


def man(sen):
    """千円 → 「約1,060万円」。やさしい表示用に丸める(元の数字も必ず並べて出す)。"""
    y = sen * 1000
    if y >= 10**8:
        o, m = divmod(round(y / 10**4), 10**4)
        return f'約{o}億{m:,}万円' if m else f'約{o}億円'
    return f'約{round(y / 10**4):,}万円'


def yen(y):
    return f'{y:,}円'


def big(y):
    if y >= 10**12:
        return f'{y / 10**12:,.1f}兆円'
    if y >= 10**8:
        return f'{y / 10**8:,.{1 if y < 10**10 else 0}f}億円'
    return f'{y / 10**4:,.0f}万円'


def jd(d):
    y, m, k = d.split('-')
    return f'{y}年{int(m)}月{int(k)}日'


def lv(a, b=None, c=None, tag='p', cls=''):
    """同じ内容を3つの言い方で。b を省くと「ふつう」と「くわしい」は a と同じ文にする。"""
    k = lambda x: f' class="{x} {cls}"'.replace(' "', '"')
    if b is None:
        return f'<{tag}{k("") if cls else ""}>{a}</{tag}>'
    if c is None:
        return f'<{tag}{k("v1")}>{a}</{tag}><{tag}{k("v23")}>{b}</{tag}>'
    return f'<{tag}{k("v1")}>{a}</{tag}><{tag}{k("v2")}>{b}</{tag}><{tag}{k("v3")}>{c}</{tag}>'


def src(url, text='元の資料'):
    return f'<a class="src" href="{e(url)}" target="_blank" rel="noopener">{e(text)}<span class="vh">(新しいタブで開く)</span></a>'


RX = re.compile('|'.join(('(?<!協)' if w.startswith('議会') else '') + re.escape(w) for w in sorted(RUBY, key=len, reverse=True)))


def ruby(body):
    """ページの中で最初に出てきた言葉にだけ、ふりがなをつける。"""
    seen, skip, out = set(), 0, []
    for part in re.split(r'(<[^>]+>)', body):
        if part.startswith('<'):
            t = re.match(r'</?([a-z0-9]+)', part)
            if t and t.group(1) in ('script', 'style', 'title', 'option', 'select', 'textarea', 'button', 'svg', 'pre', 'label'):
                skip += -1 if part.startswith('</') else 1
            out.append(part)
        elif skip > 0:
            out.append(part)
        else:
            def f(m):
                w = m.group(0)
                if w in seen:
                    return w
                seen.add(w)
                return f'<ruby>{w}<rp>(</rp><rt>{RUBY[w]}</rt><rp>)</rp></ruby>'
            out.append(RX.sub(f, part))
    return ''.join(out)


PAGES = []
# 見た目を変えたとき、前に来た人の画面に古い部品が残らないようにする
VER = hashlib.sha256(b''.join(open(f'{S}/{n}', 'rb').read().replace(b'\r', b'') for n in ('style.css', 'app.js'))).hexdigest()[:8]


def page(path, title, desc, body, og='og.png', cls='', index=True):
    depth = path.count('/')
    r = '../' * depth
    full = SITE if path == 'index.html' else f'{title}｜{SITE}'
    cur = path.split('/')[0].replace('gikai', 'ken')
    hit = path if any(path == h for _, a in MENU for h, _ in a) else {'ken': 'ken/index.html', 'kokkai': 'kokkai/index.html', 'zei': 'zei/index.html', 'seika': 'seika/index.html'}.get(cur)
    nav = ''.join(f'<h2>{g}</h2><ul>' + ''.join(f'<li><a href="{r}{h}"{" aria-current=page" if hit == h else ""}>{t}</a></li>' for h, t in a) + '</ul>' for g, a in MENU)
    if path.split('/')[0] in ('kaigai', 'giin', 'iinkai', 'seimu.html', 'kousai.html', 'kimatta.html'):
        body = '<nav class="fk" aria-label="福岡県議会のページ"><a href="{r}ken/fukuoka.html">福岡県</a>' + ''.join(f'<a href="{{r}}{h}"{" aria-current=page" if h.split("/")[0] == cur else ""}>{t}</a>' for h, t, _ in FUKUOKA) + '</nav>' + body
    url = BASE + (path[:-10] if path.endswith('index.html') else path)
    body = ruby(body.replace('{r}', r))
    doc = f'''<!DOCTYPE html>
<html lang="ja" data-level="1" data-ruby="on">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{MOVE}
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:title" content="{e(full)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{BASE}img/{og}"><meta name="twitter:card" content="summary_large_image">
{'' if index else '<meta name="robots" content="noindex">'}
<link rel="icon" href="{r}img/icon.svg" type="image/svg+xml">
<script>try{{var d=document.documentElement,l=localStorage.getItem('level'),b=localStorage.getItem('ruby');if(/^[123]$/.test(l||''))d.dataset.level=l;d.dataset.ruby=b||(d.dataset.level==='1'?'on':'off')}}catch(_){{}}document.documentElement.classList.add('js')</script>
<link rel="stylesheet" href="{r}style.css?v={VER}">
{COUNT}
</head>
<body class="{cls}" data-root="{r}">
<a class="skip" href="#main">本文へ</a>
<header class="top">
<div class="bar"><button type="button" id="mb" aria-expanded="false" aria-controls="side"><i aria-hidden="true"></i>メニュー</button><a class="logo" href="{r}index.html">{LOGO}{SITE}</a>
<div class="ctl"><fieldset class="lvl"><legend class="vh">文章のくわしさ</legend>
<button type="button" data-l="1">やさしい</button><button type="button" data-l="2">ふつう</button><button type="button" data-l="3">くわしい</button></fieldset>
<button type="button" id="rb" aria-pressed="true">ふりがな</button></div></div>
</header>
<div class="cols">
<nav id="side" aria-label="メニュー"><a class="top1" href="{r}index.html"{' aria-current=page' if path == 'index.html' else ''}>最初のページ</a>{nav}</nav>
<div id="scrim" hidden></div>
<div class="page">
<main id="main">
{body}
</main>
{FOOTART}
<footer>
<div class="share"><button type="button" class="btn" data-share>このページを人に送る</button></div>
<p>{FOOT}</p>
<p><a href="{r}about.html">このサイトの約束</a><a href="{r}about.html#fix">まちがいを知らせる・反論する</a><a href="{r}jugyo.html">授業で使う</a><a href="{r}data.html">データをもらう</a><a href="{REPO}">つくり方(GitHub)</a></p>
</footer>
</div></div>
<script src="{r}app.js?v={VER}" defer></script>
</body></html>
'''
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(doc)
    if index:
        PAGES.append(url)


# ------------------------------------------------------------ 計算
PAID = [t for t in T if t['total']]
SUM = sum(t['total'] for t in PAID)
DONE = ('覚書', '協定書', '取決め', '宣言', '決定')


def deals(t):
    return [x for x in t['left'] if any(k in x for k in DONE) and '出席' not in x]


def ratio(h):
    return h['yen'] / h['std'] if h['yen'] and h['std'] else None


def maxratio(t):
    return max([ratio(h) or 0 for h in t['hotel']] or [0])


# ------------------------------------------------------------ 部品
def receipt(t, r, link=True, h='h3'):
    rows = ''
    if t['total']:
        for k, n in (('giin', '議員の旅費'), ('staff', '職員の旅費'), ('itaku', '旅行会社などへの委託費')):
            rows += f'<div><dt>{n}</dt><dd>{t[k] * 1000:,}円</dd></div>'
        rows += f'<div class="sum"><dt>合計</dt><dd>{t["total"] * 1000:,}円</dd></div>'
    else:
        rows = '<div class="sum"><dt>合計</dt><dd class="na">議会の資料に金額なし</dd></div>'
    a = f'<a href="{r}kaigai/{t["id"]}.html">{e(t["dest"])}</a>' if link else e(t['dest'])
    return f'''<article class="receipt"><header><p class="when">{jd(t["start"])}〜{int(t["end"][5:7])}月{int(t["end"][8:])}日</p>
<{h}>{a}</{h}><p>{e(t["easy"])}</p></header><dl>{rows}</dl></article>'''


def hotelbars(t):
    mx = max([h['yen'] or 0 for h in t['hotel']] + [h['std'] or 0 for h in t['hotel']] + [1])
    o = ''
    for h in t['hotel']:
        if not h['yen']:
            continue
        q = ratio(h)
        w = f'基準の{q:.1f}倍' if q > 1.049 else '基準とほぼ同じか、それより安い'
        o += f'''<tr><th scope="row">{e(h["city"])}<br><small>{e(h["role"])}</small></th><td>
<div class="hb"><i style="width:{h['yen'] / mx * 100:.1f}%"></i><b>{yen(h['yen'])}</b></div>
<div class="hb std"><i style="width:{h['std'] / mx * 100:.1f}%"></i><b>基準 {yen(h['std'])}</b></div></td><td class="x">{w}</td></tr>'''
    return f'<table class="hotel"><caption class="vh">1泊の宿泊費と基準額</caption><thead class="vh"><tr><th>場所と役</th><th>1泊の額と基準額</th><th>くらべると</th></tr></thead><tbody>{o}</tbody></table>' if o else ''


def bars(rows, unit='', hi=None):
    """rows: (名前, 値, 表示文字)"""
    mx = max(v for _, v, _ in rows) or 1
    return '<ol class="bars">' + ''.join(
        f'<li{" class=hi" if n == hi else ""}><span>{e(n)}</span><i><b style="width:{v / mx * 100:.1f}%"></b></i><em>{e(s)}{unit}</em></li>' for n, v, s in rows) + '</ol>'


def subs(x):
    # 「題名 1．小見出し 2．小見出し」を、小見出しごとに改行する
    a, *b = re.split(r'\s+(?=\d{1,2}．)', x)
    return e(a) + (f'<ul class="sub">{"".join(f"<li>{e(i)}</li>" for i in b)}</ul>' if b else '')


def qlist(qs, who=False, base='giin/'):
    o = ''
    for q in qs:
        nm = ''
        if who:
            nm = f'<a href="{{r}}{base}{q["member"]}.html">{e(q["name"])}</a> ' if q['member'] else e(q['name']) + ' '
        memo = '<p class="note">府議会だよりに載った、主な質問1つです。</p>' if q.get('part') else '<p class="note">会派の2人で行った質問です。どちらが何を聞いたかは、分けて載っていません。</p>' if q.get('pair') else ''
        its = '<ul>' + ''.join(f'<li>{subs(x)}</li>' for x in q['items']) + '</ul>' if q['items'] else '<p class="note">質問の題名は、公式ページに見つかりませんでした。</p>'
        o += f'<li><p class="when">{nm}{jd(q["date"])} {q["kind"]} {src(q["url"], "公式ページ")}</p>{its}{memo}</li>'
    return f'<ul class="qs">{o}</ul>'


# ------------------------------------------------------------ ページ
KEN = load('ken.json')
KP, KA = KEN['prefs'], KEN['all']
KS = {p['name']: p for p in KP}
OMB = {p['name']: p for p in PF['prefs']}
SG = load('seigan.json')  # 請願・陳情の出し方を案内する、議会の公式ページ
assert set(SG) == {p['slug'] for p in KP}
# えらんだ議会の出し方のページへ案内するための表。1 は領収書をもうネットで公開している議会
SGJ = '<script type="application/json" id="sg">' + json.dumps({p['slug']: [SG[p['slug']], int(OMB[p['name']]['receipt_net'] == 15)] for p in KP}, ensure_ascii=False) + '</script>'
SGL = '<details class="tmpl"><summary>47議会の提出先をぜんぶ見る</summary><ul class="names">' + ''.join(f'<li>{src(SG[p["slug"]], p["name"] + "議会")}</li>' for p in KP) + '</ul></details>'
KOPT = '<option value="">えらんでください</option>' + ''.join(f'<option value="{p["slug"]}">{p["name"]}</option>' for p in KP)


KK, KM = load('kokkai.json'), load('manual/kokkai_ken.json')
KD, YY = load('katsudo.json'), load('manual/kokkai_yoyaku.json', {})  # 活動の回数 / 発言の短いまとめ
SANB = [m for m in KK['members'] if m['house'] == '参議院']
SHUB = [m for m in KK['members'] if m['house'] == '衆議院']
KSRC = dict(shu='https://www.shugiin.go.jp/internet/itdb_annai.nsf/html/statics/syu/1giin.htm', san='https://www.sangiin.go.jp/japanese/joho1/kousei/giin/current/giin.htm',
            shu26='https://www.soumu.go.jp/senkyo/senkyo_s/data/shugiin51/index.html', san25='https://www.soumu.go.jp/senkyo/senkyo_s/data/sangiin27/index.html')


def gname(m):
    return {'各派に属しない議員': '無所属'}.get(m['group'], m['group'])


def kzone(m):
    """選ばれた所を、ふだんの言い方で。"""
    z = m['zone']
    if m['block']:
        return f'比例({z}ブロック)' if m['house'] == '衆議院' else '比例(全国)'
    t = re.match(r'(\D+)(\d*)$', z)
    ns = '・'.join(next(p['name'] for p in KP if p['name'].startswith(x)) for x in t[1].split('・'))
    return ns + (t[2] + '区' if t[2] else '')


def kblock(p):
    """1つの都道府県の国会議員。国会のページと県のページで使う。"""
    n = p['name']
    li = lambda ms, z=False: '<ul class="names">' + ''.join(f'<li>{(re.search("[0-9]+", m["zone"])[0] + "区 ") if z else ""}<a href="{{r}}kokkai/{m["id"]}.html">{e(m["name"])}</a> <small>{e(gname(m))}</small></li>' for m in ms) + '</ul>'
    shu = sorted((m for m in SHUB if not m['block'] and kzone(m).startswith(n)), key=lambda m: int(re.search(r'\d+', m['zone'])[0]))
    san = [m for m in SANB if not m['block'] and n in kzone(m).split('・')]
    bk = next(k for k, v in BLOCKS.items() if n in v.split())
    hi = [m for m in SHUB if m['block'] and m['zone'] == bk]
    assert shu and san and hi, n
    x = KM['prefs'][p['slug']]
    return f"""<h3>衆議院の、地区の議員</h3>{li(shu, True)}<p class="note">自分が何区かは、住所で決まります。{src(x['map'], n + 'の区分け(総務省)')}</p>
<h3>参議院の、{"・".join(kzone(san[0]).split("・"))}の議員</h3>{li(san)}
<details class="tmpl"><summary>衆議院の比例({bk}ブロック)の議員 {len(hi)}人</summary>{li(hi)}</details>
<p>2026年2月の衆院選で投票した人は、{n}では100人のうち約{round(x['shu2026'])}人でした。{src(KSRC['shu26'], '総務省 投票率')}</p>"""


# 決まらなかった案などは、だれの案かを題名につける(参議院は発議者の会派、衆議院は「議案提出会派」から)
PROP = {'222-1214-v003': '立憲民主の議員の案', '222-1214-v002': '国民民主の議員の案', '221-0724-v007': '国民民主の議員の案', '1DE36B6': '国民民主の案', '1DE2AA6': '国民民主の案', '1DE1E7E': '国民民主の案', '1DE2846': '中道・チームみらい・共産の案', '1DE2822': '政府の案'}
KEKKA = {'可決': '認められた', '承認': '認められた', '承諾': '認められた', '否決': '認められなかった', '修正': '中身を一部直して、認められた', '異議がない': '問題ないと決めた'}


moto = lambda t: re.sub(r'（[^（）]*(提出|送付|発議)[^（）]*）$', '', t)  # 参議院の題名の「(衆議院提出)」などをはずす

def jotai(b):  # 議案ごとの結果。同じ題名の案があるので、題名だけでは決めない
    if b['koufu'] or b['kind'] in ('閣法', '衆法', '参法') and b['result'] in ('可決', '修正') and b['san'] == '可決':
        return '法律になりました'
    if b['result'] == '否決' or b['san'] == '否決':
        return 'この案は、通りませんでした'
    if b['kind'] == '予算' and b['san'] == '可決':
        return '予算は、決まりました'
    return '国会で、認められました' if b['san'] == '承認' else ''

def jotai_san(v):
    t = v['title']
    if '（' in t and '発議' in t.rsplit('（', 1)[1]:
        kinds = ('参法',)
        if '法律案' in t and v['yes'] <= v['no']:
            return 'この案は、通りませんでした'
    else:
        kinds = ('衆法',) if '（衆議院提出）' in t else ('閣法',) if '（内閣提出' in t else ('閣法', '予算', '条約', '衆法', '承認')
    x = {jotai(b) for b in KK['bills'] if moto(b['title']) == moto(t) and b['kind'] in kinds and (b['san'] or b['koufu'])}
    return x.pop() if len(x) == 1 else ''


def ktitle(x):
    t = x.get('easy') or kshort(x['title'])
    return f'{PROP[x["id"]]}: {t}' if x['id'] in PROP else t


def kshort(t):
    """議案の長い題名を、意味を変えない範囲で短くする。もとの題名は採決のページに出す。"""
    t = re.sub(r'（[^（）]*(?:提出|送付|発議)[^（）]*）$', '', t)
    return re.sub(r'の一部を改正する(等の)?法律案$', lambda m: 'を変えるなどの法律案' if m[1] else 'を変える法律案', t)


def kokkai():
    blk = ''.join(f'<div class="dist" data-d="{p["slug"]}" hidden>{kblock(p)}</div>' for p in KP)
    kai = max(v['kai'] for v in KK['votes'])
    now, old = [v for v in KK['votes'] if v['kai'] == kai], [v for v in KK['votes'] if v['kai'] != kai]
    start = '2026-10-05'  # 第222回国会の始まり
    assert all((v['date'] >= start) == (v['kai'] == kai) for v in KK['votes'])
    bnow = [b for b in KK['bills'] if b['date'] >= start]
    body = f"""<h1>国会議員をさがす</h1>
{lv('都道府県をえらぶと、あなたの地元の国会議員が出ます。何を話し、何に賛成したかが見られます。点数や順位はつけません。', f'衆議院{len(SHUB)}人、参議院{len(SANB)}人の発言と賛否の記録です。評価や順位づけ、特定の人や政党のおすすめはしません。', cls='lead')}
<div class="find"><label>あなたの都道府県<select id="ds" data-ken>{KOPT}</select></label></div><div id="dl">{blk}</div>
<p class="go"><a class="btn" href="giin.html">名前でさがす</a><a class="btn" href="saiketsu.html">法律の賛成・反対を見る</a><a class="btn" href="{{r}}sagasu.html">発言を言葉でさがす</a></p>
<section><h2>国会は、2つの話し合いの場</h2><dl class="facts"><div><dt>衆議院</dt><dd>任期は4年。途中で解散して、選挙になることがあります。</dd></div><div><dt>参議院</dt><dd>任期は6年。3年ごとに半分をえらびます。解散はありません。</dd></div></dl><p>法律は、ふつう両方で賛成が多いと決まります。</p></section>
<section id="senkyo"><h2>次の国の選挙</h2>{ksenkyo()}</section>
<section id="seigan"><h2>国会にお願いを出す(請願)</h2>
{lv('国へのお願いは、だれでも出せます。年齢の決まりはありません。都道府県の議会への陳情とちがい、国会議員1人の紹介が必要です。', '請願は憲法16条の権利で、国籍や年齢の制限はありません。提出には議員の紹介が必要で、手続きは紹介した議員の側が行います。')}
<ol class="steps"><li><b>お願いを書く</b>下のひな形を使えます。衆議院と参議院は別々なので、両方に出すなら2通作ります。名前は自分の手で書きます。</li><li><b>紹介してくれる議員をさがす</b>上で地元の議員をえらび、公式プロフィールなどから事務所に連絡します。引き受けるかどうかは、議員が決めます。</li><li><b>議員が国会に出す</b>国会が開いている間だけ受け付けます。会期が終わる約1週間前が締め切りです。</li></ol>
<pre id="sgn">{e(SEIGAN)}</pre><button type="button" class="btn" data-copy="sgn">この文をコピー</button>
<p>{src('https://www.shugiin.go.jp/internet/itdb_annai.nsf/html/statics/tetuzuki/seigan.htm', '衆議院 請願の手続')}{src('https://www.sangiin.go.jp/jpn/annai/seigan_ikenn/seigan.html', '参議院 請願の提出')}</p></section>"""
    page('kokkai/index.html', '国会議員をさがす', '都道府県をえらぶと、地元の衆議院議員と参議院議員、発言、法律への賛成・反対が分かります。', body)
    ms = sorted(KK['members'], key=lambda m: m['kana'])
    cards = ''.join(f'<li data-s="{e(m["name"].replace(" ", "") + m["kana"].replace(" ", "") + kzone(m) + gname(m))}" data-g="{m["house"]}"><a href="{m["id"]}.html"><b>{e(m["name"])}</b><small>{e(m["kana"])}</small></a><span>{m["house"]} {e(kzone(m))}</span><span>{e(gname(m))}</span></li>' for m in ms)
    page('kokkai/giin.html', '国会議員を名前でさがす', f'国会議員{len(ms)}人を、名前、地区、会派でさがせます。', f"""<p class="crumb"><a href="index.html">国会議員をさがす</a></p><h1>国会議員を名前でさがす</h1>
<div class="find"><label>名前・地区・会派<input id="gs" type="search" placeholder="例: 北海道"></label><label>衆議院か参議院か<select id="gg"><option value="">すべて</option><option>衆議院</option><option>参議院</option></select></label><p id="gc" role="status">{len(ms)}人</p></div>
<ul class="people" id="gl" data-n="30">{cards}</ul><p><button type="button" class="btn" id="gm" hidden>もっと見る</button></p><p class="note">五十音順です。衆議院は2026年9月28日、参議院は12月23日現在の公式名簿です。{src(KSRC['shu'], '衆議院の名簿')}{src(KSRC['san'], '参議院の名簿')}</p>""")

    # 採決
    tro = {x['other']: k for k, x in TR.items()}
    def kekka(x):
        return f'<p class="ks">{x}</p>' if x else ''

    def kaiha(b, k):
        if b[k]:
            return e("、".join(b[k]))
        return 'なし(全会一致)' if b['taido'] == '全会一致' else '記録には、ありません。全会一致ではないので、欠席した会派などがあると考えられます'

    def riyuu(i):
        """なぜ賛成・反対したか。本会議の討論から。"""
        if i in tro:
            k = tro[i]
            return f'<p><a class="src" href="#{"v" if k[0] == "2" else "b"}{k}">なぜ賛成、なぜ反対?({TR[k]["house"]}での話し合い)</a></p>'
        if i not in TR:
            return ''
        x = TR[i]
        return f'<details class="tmpl"><summary>なぜ賛成、なぜ反対?</summary><p class="note">{x["house"]}の本会議で、会派の代表が話した理由です。話した順です。話さなかった会派の理由は、ここにはありません。このサイトが短く書きかえました。</p>' + ''.join(f'<p class="note">{s}した会派は、この本会議では理由を話していません。</p>' for s in ('賛成', '反対') if s not in {v['side'] for v in x['voices']}) + f'<ul class="ry">' + ''.join(f'<li><h4>{e(v["party"])}: {v["side"]}</h4><p>{e(v["easy"])}</p><p class="v3 note">会議録の言葉: 「{e(v["orig"])}」</p>{src(v["url"], "会議録")}</li>' for v in x['voices']) + '</ul></details>'

    def side(gs, i):
        return '、'.join(f'{e(g[0])}({g[i]})' for g in gs if g[i]) or 'なし'
    rows = [(v['date'], 1, f"""<li id="v{v["id"]}" data-g="参議院" data-s="{e((v["title"] + ktitle(v) + v.get("about", "")).replace(" ", ""))}"><p class="when">{jd(v["date"])} 参議院</p><h3>{e(ktitle(v))}</h3>{kekka(jotai_san(v))}<p>{e(v.get("about", ""))}</p><p><b>参議院で、{"認められた" if v["yes"] > v["no"] else "認められなかった"}</b>(賛成{v["yes"]}票、反対{v["no"]}票)</p>{riyuu(v["id"])}<details><summary>会派ごとの票</summary><p><b>賛成</b> {side(v["groups"], 1)}</p><p><b>反対</b> {side(v["groups"], 2)}</p><p><b>投票なし</b> {side(v["groups"], 3)}</p></details><p class="v23">正式な題名: {e(v["title"])}</p>{src(v["url"], "議員ごとの投票(参議院)")}</li>""") for v in KK['votes']]
    rows += [(b['date'], 0, f"""<li id="b{b["id"]}" data-g="衆議院" data-s="{e((b["title"] + ktitle(b) + b.get("about", "")).replace(" ", ""))}"><p class="when">{jd(b["date"])} 衆議院</p><h3>{e(ktitle(b))}</h3>{kekka(jotai(b))}<p>{e(b.get("about", ""))}</p><p><b>衆議院で、{KEKKA[b["result"]]}</b></p><p><b>賛成した会派</b> {kaiha(b, "yes")}</p><p><b>反対した会派</b> {kaiha(b, "no")}</p>{riyuu(b["id"])}<p class="v23">正式な題名: {e(b["title"])}</p>{src(b["url"], "審議の経過(衆議院)")}</li>""") for b in KK['bills']]
    rows.sort(key=lambda x: (x[0], x[1]), reverse=True)
    page('kokkai/saiketsu.html', '法律の賛成・反対', f'2026年の国会で決めた法律や予算{len(rows)}件に、どの会派が賛成し、反対したか。', f"""<p class="crumb"><a href="index.html">国会議員をさがす</a></p><h1>法律の賛成・反対</h1>
{lv('2026年の国会の本会議で、どの会派(議員のグループ)が賛成し、反対したかの記録です。新しい順です。', f'第221回と第222回国会の本会議の採決、{len(rows)}件です。やさしい題名と説明は、法律の本文と提案の理由をもとに、このサイトが書きました。参議院は議員ごとの投票、衆議院は会派ごとの態度が公表されています。', cls='lead')}
<div class="find"><label>さがす言葉<input id="gs" type="search" placeholder="例: 消費税"></label><label>衆議院か参議院か<select id="gg"><option value="">両方</option><option>衆議院</option><option>参議院</option></select></label><p id="gc" role="status" data-u="件">{len(rows)}件</p></div>
<p class="note">反対には、「もっと良い案がある」「進め方に問題がある」など、いろいろな理由があります。{len(TR)}本の法律は、それぞれの理由も読めます。法律は、ふつう衆議院と参議院の両方で認められると決まります。同じ法律が、衆議院と参議院で1回ずつ出ることがあります。</p>
<p id="g0" hidden>この一覧は、2026年の本会議で採決したものだけです。「消費税」「高校」「スマホ」などの言葉でためすか、<a href="{{r}}sagasu.html">議員の発言を言葉でさがして</a>ください。</p>
<details class="tmpl"><summary>なぜ賛成、なぜ反対?が読める法律 {len(TR)}本</summary><ul>{"".join(f'<li><a href="#{"v" if k[0] == "2" else "b"}{k}">{e(ktitle(next(z for z in KK["votes"] + KK["bills"] if z["id"] == k)))}</a></li>' for k in TR)}</ul></details>
<ul class="qs" id="gl" data-n="20">{"".join(x[2] for x in rows)}</ul><p><button type="button" class="btn" id="gm" hidden>もっと見る</button></p>
<p class="note">立って賛成を示すなど、議員ごとの記録が残らない参議院の採決は入っていません。</p>""")

    def vlist(xs):
        """意見が分かれたものを先に、ほぼ全員が賛成したものは折りたたむ。xs = [(割れたか, 印, 議案, リンク)]"""
        li = lambda ys: '<ul class="vl">' + ''.join(f'<li><b class="vt">{w}</b><span><a href="saiketsu.html#{h}">{e(ktitle(x))}</a>{f"<small>{e(x['about'])}</small>" if x.get("about") else ""}</span></li>' for _, w, x, h in ys) + '</ul>'
        a, z = [x for x in xs if x[0]], [x for x in xs if not x[0]]
        return (f'<h3>意見が分かれたもの</h3><p class="note">「反対」には、中身ではなく、やり方やお金の出どころに反対のこともあります。</p>{li(a)}' if a else '') + (f'<details class="tmpl"><summary>ほとんどの議員や会派が賛成したもの {len(z)}件</summary>{li(z)}</details>' if z else '')

    def matome(m):
        y = YY.get(m['id'])
        if not y:
            d = KD['members'][m['id']]
            t = ('司会や報告、手続き、質問が中心で、短くまとめられる意見は見つけられませんでした。' if d['meet'] else '会議の司会(委員長など)としての発言が中心です。' if d['chair'] else 'この期間の会議録に、発言は見つかりませんでした。')
            return f'<section class="mt"><h2>1分でわかる、国会で話したこと</h2><p>{t}{"話した会議はあります。下の「会議録を開く」で読めます。" if d["meet"] or d["chair"] else ""}</p></section>'
        li = ''.join(f'<li>{e(t)} {src(u, "会議録")}</li>' for t, u in y)
        return f"""<section class="mt"><h2>1分でわかる、国会で話したこと</h2><ul>{li}</ul>{lv('会議録をもとに、このサイトがAIで短くまとめました。くわしい言い方は「会議録」で確かめてください。', '2026年2月18日からの会議録で、意見や要望を述べた部分をAIで要約しました。発言の全部ではなく、選んだのは多くて3つの会議です。正確な言い方と前後は、会議録で確かめてください。', cls='note')}</section>"""

    def katsudo(m):
        d, mid = KD['members'][m['id']], KD['mid'][m['house']]
        n0 = lambda x: f'{x:g}'
        def bar(t, k, note):
            hi = max(d[k], mid[k], 1)
            row = lambda n, v, c: f'<div class="kb {c}"><span>{n}</span><i style="--w:{v / hi * 100:.0f}%"></i><b>{n0(v)}回</b></div>'
            return f'<div class="kg"><h3>{t}</h3>{row("この人", d[k], "me")}{row("真ん中の人", mid[k], "")}<p class="note">{note}</p></div>'
        o = bar('会議で話した', 'meet', f'{m["house"]}の本会議と委員会のうち、発言した会議の数です。' + (f'このほか、司会(委員長など)をした会議が{d["chair"]}回あります。' if d['chair'] else ''))
        if not d['meet'] and not d['chair']:
            o = '<p>会議での発言は、0回でした。役目や会派によって、話す機会は大きくちがいます。</p>' + o
        fx = f'<div><dt>政府への質問書</dt><dd>{d["q"]}回<small>「質問主意書」です。内閣は文書で答えます。</small></dd></div><div><dt>自分たちで出した法案</dt><dd>{d["bill"]}件<small>提出者として名前がのったものです。</small></dd></div>'
        if 'vote' in d:
            fx += f'<div><dt>本会議の投票</dt><dd>{d["vote"][1]}回のうち{d["vote"][0]}回<small>議長は、ふつう投票しません。</small></dd></div>'
        if d['role']:
            fx += f'<div><dt>政府の役目</dt><dd>{e("、".join(d["role"][:4]))}<small>2026年の会議で、この役目で話した記録があります。大臣などは、質問に答える側です。</small></dd></div>'
        return f"""<section><h2>国会での活動</h2><p>2026年2月18日から{jd(KD["until"][m["house"]])}までの会議録から数えました。</p>{o}<dl class="facts">{fx}</dl>
{lv('回数が多いほど良い議員、というわけではありません。入っている会派の大きさや、役目によって、話せる時間がちがいます。地元での仕事や、法案を作る話し合いは、ここに出ません。「真ん中の人」は、多い順にならべたとき、ちょうど真ん中に来る議員です。', '「真ん中の人」は、同じ院の議員を回数の順に並べたときの中央の人(中央値)です。質問時間は会派の人数で割り当てられ、大臣、議長、委員長は機会がちがいます。会議録の公開には日数がかかるため、最近の会議は入っていないことがあります。途中で議員になった人は少なくなります。', cls='note')}</section>"""

    # 1人ずつ
    W = {'a': '賛成', 'h': '反対', 'n': '投票なし'}
    for m in KK['members']:
        nm, shu = m['name'].replace(' ', ''), m['house'] == '衆議院'
        if shu:
            g = [(b, '賛成' if m['group'] in b['yes'] else '反対' if m['group'] in b['no'] else '') for b in bnow]
            g = [x for x in g if x[1]]
            tr = vlist([(bool(b['no']), w, b, 'b' + b['id']) for b, w in g])
            sec = f"""<section><h2>会派が賛成したこと、反対したこと</h2>
{lv('衆議院は、1人ずつの賛成・反対をふつう公表しません。ここにあるのは、入っている会派(議員のグループ)の答えです。', f'衆議院本会議の採決は多くが起立などで行われ、公表されるのは会派ごとの態度です。{nm}議員本人の投票とは限りません。')}
{f'<p>会派「{e(gname(m))}」の、2026年10月からの国会での記録です。</p>{tr}' if g else '<p>無所属の議員の賛否は、公表されている資料にありません。</p>' if m['group'] == '無所属' else '<p>この会派の記録は、公表されている資料に見つかりませんでした。</p>'}</section>"""
            term = f'<div><dt>当選</dt><dd>衆議院{m["terms"]}回{f"、参議院{m['terms_san']}回" if m["terms_san"] else ""}</dd></div>'
        else:
            i = SANB.index(m)
            tr = vlist([(v['no'] >= 10, W[v['by'][i]], v, 'v' + v['id']) for v in now if v['by'][i] in W])
            sec = f"""<section><h2>賛成したこと、反対したこと</h2><p>2026年10月からの国会の、参議院本会議での投票です。</p>{tr}
<div id="v0" data-i="{i}" data-kai="{kai}"><button type="button" class="btn">その前の国会の投票も見る</button><p role="status"></p><ul class="vl"></ul></div>
<p class="note">「投票なし」の理由は、公式ページに書かれていません。欠席のほか、議長の役目などがあります。</p></section>"""
            term = f'<div><dt>任期</dt><dd>{jd(m["until"])}まで</dd></div>'
        q = quote(nm)
        body = f"""<p class="crumb"><a href="index.html">国会議員をさがす</a></p><h1>{e(m["name"])}<small>{e(m["kana"])}</small></h1>
<dl class="facts"><div><dt>どこの議員</dt><dd>{m["house"]}</dd></div><div><dt>選ばれた所</dt><dd>{e(kzone(m))}</dd></div><div><dt>会派</dt><dd>{e(gname(m))}</dd></div>{term}</dl>{"<p class=note>会派は、国会でいっしょに動くグループです。名前に「無所属」とある会派には、党に入っていない議員も入ります。</p>" if "無所属" in gname(m) else ""}{"<p class=note>比例は、政党に入れる票で決まる議員です。</p>" if "比例" in kzone(m) else ""}{src(m["url"], "公式プロフィール")}
{matome(m)}{katsudo(m)}{sec}
<section><h2>発言をそのまま読む</h2><details class="tmpl" id="kd"><summary>会議録を開く</summary><form class="find" id="kf" data-n="{e(nm)}" data-h="{m["house"]}"><label>この人の発言から、言葉でさがす<input id="kq" type="search" placeholder="例: 給食"></label><button class="btn main">さがす</button></form>
<p id="ks" role="status">新しい発言を、国会の会議録からさがします。</p><div id="kl"></div><noscript>{src("https://kokkai.ndl.go.jp/api/speech?maximumRecords=10&speaker=" + q, "会議録の記録を見る")}</noscript>
<p class="note v23">同じ名前の別の人の発言がまざることがあります。</p><p class="note">発言は、国立国会図書館の「国会会議録検索システム」からその場で取り寄せます。入れた言葉は同館へ送られます。</p></details></section>
<section><h2>ご本人・事務所の方へ</h2><p>まちがいの訂正と反論を受け付けます。反論はこのページに載せます。<a href="{{r}}about.html#fix">知らせ方を見る</a></p></section>"""
        page(f'kokkai/{m["id"]}.html', f'{nm}議員の記録', f'{m["house"]} {kzone(m)}選出、{nm}議員の国会での発言と、法律への賛成・反対。', body)


def ksenkyo():
    return f"""<dl class="facts"><div><dt>参議院</dt><dd>次は<b>2028年の夏</b>の見こみです。いまの議員の半分は、任期が2028年7月25日までです。{src(KSRC['san'], '参議院の名簿')}</dd></div>
<div><dt>衆議院</dt><dd>日にちは<b>決まっていません</b>。解散がなければ、いまの任期は2030年2月までです。前の選挙は2026年2月8日でした。{src(KSRC['shu26'], '総務省')}</dd></div></dl>
<p>前の選挙で投票した人は、100人のうち衆議院(2026年2月)が約{round(KM['all'])}人、参議院(2025年7月)が約59人でした。<span class="v23">投票率は{KM['all']}%と58.51%です。</span>{src(KSRC['san25'], '総務省 参院選の投票率')}</p>
<p>衆議院の議員は、これから減ります。465人のうち、比例の31人をなくす法律が2026年12月23日に決まりました。いつの選挙から変わるかは、別の法律で決めます。{src('https://www.shugiin.go.jp/internet/itdb_gian.nsf/html/gian/honbun/houan/g22205003.htm', '法律の案')}<a href="{{r}}kokkai/saiketsu.html#v222-1223-v004">どの会派が賛成したか</a></p>"""


def per10k(o):
    """使ったお金を1万円に縮める。端数は大きい順に1円ずつ配り、合計を必ず1万円にする。"""
    raw = {k: v * 10000 / sum(o['money'].values()) for k, v in o['money'].items()}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: out[k] - raw[k])[:10000 - sum(out.values())]:
        out[k] += 1
    assert sum(out.values()) == 10000
    return out


def kreceipt(o, name, n=9):
    r = sorted(((k, v) for k, v in per10k(o).items() if k != 'hoka'), key=lambda x: -x[1])
    rest = 10000 - sum(v for _, v in r[:n])
    return (f'<span class="when">{e(name)}の2024年度の支出を1万円に縮めると</span><span class="lines">' + ''.join(f'<span><i>{TSUKAI[k][0]}</i><i>{v:,}円</i></span>' for k, v in r[:n])
            + f'<span><i>ほか{len(r) - n + 1}つ</i><i>{rest:,}円</i></span></span><span class="sum"><i>合計</i><i>10,000円</i></span>')


def crowd(t):
    return f'<div class="crowd" role="img" aria-label="100人のうち投票した人は約{round(t)}人">{"".join(f"<i{chr(32) + "class=on" if i < round(t) else ""}></i>" for i in range(100))}</div>'


def klist(r):
    return ''.join(f'<div><h3>{a}</h3><p class="chips">{"".join(f"""<a href="{r}ken/{KS[n]["slug"]}.html">{n}</a>""" for n in ns.split())}</p></div>' for a, ns in CHIHO)


def pick(r):
    return f'<form class="find kf"><label>あなたの都道府県<select data-ken>{KOPT}</select></label><button class="btn main">見る</button><noscript><a href="{r}ken/index.html">一覧から見る</a></noscript></form>'


def shuchou(n):
    """県の議会のほかに、知事や大きな市の選挙があるか。data/manual/chiji.json(総務省の任期の表と特例法で確かめたもの)。"""
    c, o = CHIJI, ''
    if n in c['hayai']:  # 4月より前に知事の選挙がある県。市の選挙は下で足す
        d, u, t = c['hayai'][n]
        o = f'<p><b>{n}の知事の選挙は、{jd(d)}です。</b></p>{src(u, t)}'
    mayor, gikai_ = c['shichou'].get(n, []), c['shigi'].get(n, [])
    s = [f'{n}の知事の選挙'] if n in c['chiji'] else []
    for city in dict.fromkeys(mayor + gikai_):
        s.append(f'{city}の' + 'と'.join(w for w, a in (('市長', mayor), ('市議会', gikai_)) if city in a) + 'の選挙')
    if not s:
        return o
    links = ''.join(src(u, t) for u, t in c['src']) + (src(*c['sakai']) if '堺市' in mayor else '')
    return o + f'<p><b>2027年4月11日には、{"、".join(s)}もあります。</b></p>{links}'


def shimachi(n):
    """4月25日に選挙がある市区町村の一覧。data/shi.json(scripts/build_shi.py が総務省の任期の表から作る)。"""
    rows = SHI['prefs'].get(n, [])
    mei = '区や市や町や村' if n == '東京都' else '市や町や村'
    note = f'<p class="note">{jd(SHI["asof"])}の任期の表から出しました。辞職や解散で、日が変わることがあります。行く前に、住んでいる所の選挙管理委員会で確かめてください。指定都市は4月11日です。</p>{src(SHI["source"], "総務省 任期が終わる日の表")}'
    b = SHI['betsu'].get(n, [])
    other = ''
    if b:
        li = ''.join(f'<li><span>{e(m)}の{(("市長" if m.endswith("市") else "区長" if m.endswith("区") else "町長や村長") if w == "長" else "議会")}</span><b>{jd(d)}</b></li>' for m, w, d, _ in sorted(b, key=lambda x: x[2]))
        other = f'<p><b>次の所は、4月25日ではなく、別の日に選挙があります。</b></p><ul class="jb">{li}</ul>' + ''.join(src(u, f'{n}の選挙の予定') for u in dict.fromkeys(x[3] for x in b))
    if not rows:
        return f'{other}<p>4月25日に選挙がある{mei}は、表では見つかりませんでした。</p>{note}'
    g = [('首長と議会', [x[0] for x in rows if x[1] and x[2]]), ('首長だけ', [x[0] for x in rows if x[1] and not x[2]]), ('議会だけ', [x[0] for x in rows if x[2] and not x[1]])]
    h = SHI['hayai'].get(n, [])
    body = ''.join(f'<h3>{t.replace("首長", "市長や町長")}({len(a)})</h3><ul class="names">{"".join(f"<li>{e(m)}{chr(8251) if m in h else str()}</li>" for m in a)}</ul>' for t, a in g if a)
    body += '<p>※の所は、<b>4月25日にならないことがあります</b>(任期が3月中に終わる、別の選挙と同じ日にする、など)。早めに確かめてください。</p>' if h else ''
    return other + f'<details class="tmpl" id="shi"><summary>4月25日に選挙がある{mei}を見る({len(rows)})</summary>{body}{note}</details>'


def kotae(p):
    """投票のページで、県をえらんだ人に出す短い答え。くわしい話は県のページ。"""
    n, c, slug = p['name'], CHIJI, p['slug']
    a = ([f'{n}の知事'] if n in c['chiji'] else []) + ([f'{n}議会の議員'] if p['next'] else [])
    mayor, gikai_ = c['shichou'].get(n, []), c['shigi'].get(n, [])
    shi = ''.join(f'{x}の人は、{"と".join(w for w, v in (("市長", mayor), ("市議会の議員", gikai_)) if x in v)}もえらびます。' for x in dict.fromkeys(mayor + gikai_))
    d1 = (f'{"と、".join(a)}をえらびます。' if a else f'{n}の知事や議会の選挙はありません。') + shi
    rows = SHI['prefs'].get(n, [])
    mei = '区や市や町や村' if n == '東京都' else '市や町や村'
    who = f'{"と".join(e(x[0]) for x in rows)}だけです' if len(rows) <= 3 else f'{len(rows)}の{mei}です'
    d2 = f'{n}で選挙があるのは、{who}。自分の所があるか、確かめてください。<a href="ken/{slug}.html#shi">どこであるかを見る</a>' if rows else f'選挙がある{mei}は、表では見つかりませんでした。'
    o = f'<h4>4月11日(日)</h4><p>{d1}</p><h4>4月25日(日)</h4><p>{d2}</p>'
    cal = (['<a class="btn" href="senkyo-0411.ics" download>4月11日をカレンダーに入れる</a>'] if a or shi else []) + (['<a class="btn" href="senkyo-0425.ics" download>4月25日を入れる</a>'] if rows else [])
    o += f'<p class="go">{"".join(cal)}</p>' if cal else ''
    if n in c['hayai']:
        day, u, t = c['hayai'][n]
        o += f'<p><b>{n}の知事の選挙は、{jd(day)}です。</b></p>{src(u, t)}'
    if not p['next']:
        o += f'<p>次の{n}議会の選挙は、{p["next_text"]}の見こみです。早まることもあります。</p>'
    o += f'<p>前の{n}議会の選挙で投票した人は、100人のうち約{round(p["turnout"])}人でした。</p>'
    return o + ''.join(src(u, t) for u, t in c['src']) + src(p['vote_url'], p['vote_name'])


def tohyo1(p):
    """1つの都道府県の選挙のまとめ。県のページで使う。"""
    u = p['uncontested']
    t = f'<p>次の{p["name"]}議会議員選挙は、<b>{p["next_text"]}</b>です。</p>' if p['next'] else f'<p>次の{p["name"]}議会議員選挙は、<b>{p["next_text"]}</b>の見こみです。4年の任期から計算した目安で、早まることもあります。</p>'
    t += shuchou(p['name'])
    t += f'<p>前の選挙({jd(p["last"])})で投票した人は、100人のうち約{round(p["turnout"])}人でした。<span class="v23">投票率は{p["turnout"]:.2f}%です。</span></p>{crowd(p["turnout"])}'
    if u and u['seats']:
        t += f'<p>{u["of"]}議席のうち<b>{u["seats"]}議席は、投票なしで決まりました</b>。立候補した人が、えらぶ人数を超えなかった地区です。</p>'
        t += f'<p class="v23">無投票は{u["of_districts"]}選挙区のうち{u["districts"]}選挙区です。投票率は、投票があった選挙区だけの数字です。</p>'
    if not u:
        t += '<p class="v23">投票なしで決まった地区があるときは、投票率は、投票があった地区だけの数字です。</p>'
    return t + src(p['vote_url'], p['vote_name']) + (src(KEN['source']['muto'], '総務省 無投票の状況') if u else '') + (src(KEN['source']['law'], '次の投票日を決めた法律') if p['next'] else '')


def ken():
    top = max(KA['money'], key=KA['money'].get)
    body = f"""<h1>47都道府県の、お金と選挙</h1>
{lv('あなたの都道府県が、何にお金を使っているか。次の選挙はいつか。1つのページで見られます。', '総務省の決算と選挙結果から、47都道府県を同じ形でまとめました。', cls='lead')}
{pick('{r}')}
<p>{len(GIKAIS)}の都道府県は、<a href="{{r}}kengiin.html">議会の議員を1人ずつ見られます</a>。</p>
<section class="kl">{klist('{r}')}</section>
<section><h2>47都道府県をまとめてくらべる</h2>
<div class="scroll"><table class="list"><caption>1万円あたりの使い道と、前の選挙の投票率(北から順)</caption><thead><tr><th>都道府県</th>{''.join(f'<th>{TSUKAI[k][0]}</th>' for k in ('kyoiku', 'fukushi', 'doboku', 'shakkin'))}<th>投票率</th></tr></thead><tbody>
<tr class="on"><th scope="row">全国(47の合計)</th>{''.join(f'<td class="n">{per10k(KA)[k]:,}円</td>' for k in ('kyoiku', 'fukushi', 'doboku', 'shakkin'))}<td class="n">―</td></tr>
{''.join(f'<tr><th scope="row"><a href="{p["slug"]}.html">{p["name"]}</a></th>' + ''.join(f'<td class="n">{per10k(p)[k]:,}円</td>' for k in ('kyoiku', 'fukushi', 'doboku', 'shakkin')) + f'<td class="n">{p["turnout"]:.1f}%</td></tr>' for p in KP)}</tbody></table></div>
<p class="note">多いほど良い、少ないほど悪いという数字ではありません。人口、広さ、災害の有無などで変わります。選挙の年は都道府県によってちがいます。</p>{src(KEN['source']['money'], '総務省 2024年度の決算')}
<p><a class="btn" href="{{r}}zenkoku.html">議会の公開度をくらべる</a></p></section>"""
    page('ken/index.html', '47都道府県の、お金と選挙', '都道府県をえらぶと、1万円あたりの使い道、次の選挙の日、議会の公開度が分かります。', body)
    al = per10k(KA)

    def mae(p):
        """前の年度とくらべて、合計と、いちばん増えた・減った使い道。"""
        a, b = p['prev']['total'] * 1000, p['total'] * 1000
        oku = lambda v: f'{v // 10**12}兆{round(v % 10**12 / 10**8):,}億円' if v >= 10**12 else big(v)
        x = {k: (p['money'][k] - p['prev']['money'][k]) * 1000 for k in p['money'] if k != 'hoka'}
        up, dn = max(x, key=x.get), min(x, key=x.get)
        li = ''.join(f'<li><span>{t}<br>{TSUKAI[k][0]}</span><b>{oku(p["prev"]["money"][k] * 1000)} → {oku(p["money"][k] * 1000)}</b></li>' for t, k in (('いちばん増えた', up), ('いちばん減った', dn)) if (x[k] > 0) == (t == 'いちばん増えた') and x[k])
        return f'''<section id="mae"><h2>前の年とくらべると</h2>{bars([('2023年度', a, oku(a)), ('2024年度', b, oku(b))], hi='2024年度')}
<ul class="jb">{li}</ul><p class="note">増えた、減っただけでは、良い悪いは決まりません。理由は、この表には書かれていません。</p>{src(KEN['source']['prev'], '総務省 2023年度の決算')}</section>'''

    for p in KP:
        n, m, o = p['name'], per10k(p), OMB[p['name']]
        sp, inc = o['fy2024']['spent'], o['fy2024']['income']
        rows = ''.join(f'<tr><th scope="row">{TSUKAI[k][0]}<small>{TSUKAI[k][1]}</small></th><td class="n">{m[k]:,}円</td><td class="n">{al[k]:,}円</td><td class="n">{big(p["money"][k] * 1000)}</td></tr>' for k in sorted(p['money'], key=lambda k: -p['money'][k]) if p['money'][k])
        dif = sorted((k for k in m if k != 'hoka'), key=lambda k: al[k] - m[k])[:2]
        note = '<p class="note">東京都は、ほかの県では市がしている仕事の一部もしています。そのため、ほかの道府県とそのままくらべられません。</p>' if n == '東京都' else ''
        fk = ''
        if n == '福岡県':
            fk = f"""<section><h2>福岡県議会を、もっとくわしく</h2><p>海外活動や政務活動費まで、1件ずつの記録を集めてあります。</p><ul class="acts">{''.join(f'<li><h3><a href="{{r}}{h}">{t}</a></h3><p>{d}</p></li>' for h, t, d in FUKUOKA)}</ul></section>{chiku('fukuoka', n)}{shinchaku()}"""
        if p['slug'] in GK:
            fk = chiku(p['slug'], n)
        names = f'<a href="{{r}}{"giin" if n == "福岡県" else "gikai/" + p["slug"]}/index.html">{"議員の名前と、質問したことを見る" if p["slug"] == "fukuoka" or (p["slug"] in GK and GK[p["slug"]]["questions"]) else "議員の名前と会派を見る"}</a>' if p['slug'] in GIKAIS else '議会の公式ページで見られます。'
        body = f"""<p class="crumb"><a href="index.html">47都道府県</a></p><h1>{n}の、お金と選挙</h1>
<section class="sumup"><div>{lv(f'{n}が2024年度に使ったお金は、{big(p["total"] * 1000)}です。人口で割ると、1人あたり約{round(p["total"] * 1000 / p["pop"] / 10000):,}万円になります。', f'{n}の2024年度の歳出は{p["total"] * 1000:,}円(普通会計)です。2025年1月1日の人口{p["pop"]:,}人で割ると、1人あたり約{round(p["total"] * 1000 / p["pop"] / 1000) * 1000:,}円です。', cls='lead')}
<p>47都道府県の合計とくらべて多めなのは、{"と".join(f"<b>{TSUKAI[k][0]}</b>" for k in dif)}です。多いから悪い、とは言えません。広さ、人口、災害でも変わります。</p><p>増やすか減らすかは、知事が案を出し、議会が決めます。その議員をえらぶ次の選挙は、<b>{p["next_text"]}</b>{"です" if p["next"] else "の見こみです"}。</p>{note}{src(KEN['source']['money'], '総務省 2024年度の決算')}{src(KEN['source']['popk'], '総務省 人口')}</div>
<div class="receipt total" id="tsukai">{kreceipt(p, n)}</div></section>
<section><details class="tmpl"><summary>使い道をぜんぶ見る</summary><div class="scroll"><table class="list"><caption>1万円あたりの使い道</caption><thead><tr><th>使い道</th><th>{n}</th><th>全国(47の合計)</th><th>実際の金額</th></tr></thead><tbody>{rows}</tbody></table></div><p class="note">会社への貸付など、あとで返ってくるお金も入っています。国から来たお金で行う仕事も入っています。</p></details></section>
{mae(p)}
{kashi(p)}
<section id="senkyo"><h2>選挙</h2>{tohyo1(p)}
<p>{n}の議員は、{n[-1]}のお金の使い方を決める人たちです。<a href="#tsukai">何に使っているかを見る</a>。何をふやして、何をへらしてほしいかを考えて、{"候補者の考えとくらべてみてください" if p["next"] else "選挙までは、いまの議員が話したことを見ておけます"}。</p>{"" if p["slug"] in GIKAIS or n == "福岡県" else f'<p>いまの議員の名前や、話したことは、<a href="{e(p["url"])}">{n}議会の公式ページ</a>で「議員名簿」「会議録」をさがしてください。</p>'}<p>2027年4月25日には、{"区や市や町や村" if n == "東京都" else "市や町や村"}の選挙がある所もあります。</p>
{shimachi(n)}
<p class="go"><a class="btn" href="{{r}}tohyo.html">投票のしかたを見る</a><a class="btn" href="{{r}}tohyo.html#mayou">だれに入れるか、どう決める?</a></p></section>
<section><h2>{n}議会</h2><dl class="facts"><div><dt>議員の定数</dt><dd>{p["seats"]}人(2025年7月){TEISU.get(n, "")} {src(KEN['source']['seats'], '定数の一覧')}</dd></div>
<div><dt>議会にかかるお金</dt><dd>{big(p["money"]["gikai"] * 1000)}(2024年度)。1万円のうち{m["gikai"]}円です。</dd></div>
<div><dt>議員の活動費</dt><dd>{big(sp)}を使いました(2024年度の政務活動費)。渡されたお金の{sp / inc * 100:.1f}%です。</dd></div>
<div><dt>領収書</dt><dd>{RYOSHU[o["receipt_net"]]} {src(PF['source'], '市民オンブズマンの調査')}</dd></div>
<div><dt>議員の名前</dt><dd>{names} {src(p["url"], n + '議会')}</dd></div></dl></section>{fk}
{kenshiryo(p["slug"], n)}
<section id="kokkai"><h2>{n}の国会議員</h2>{kblock(p)}</section>
<section><h2>{n}に、声をとどける</h2><p class="go"><a class="btn main" href="{{r}}onegai.html">議会へのお願いを書く</a><a class="btn" href="{e(SG[p["slug"]])}" target="_blank" rel="noopener">お願いの提出先(議会の公式ページ)</a><a class="btn" href="{{r}}kaiji.html">資料を見せてもらう</a></p></section>"""
        page(f'ken/{p["slug"]}.html', f'{n}の、お金と選挙', f'{n}の1万円あたりの使い道、次の{n}議会議員選挙、前回の投票率、議会の公開度。', body, cls='k-' + p['slug'])


def kashi(p):
    """県の借金と貯金の残り。多い少ないの順位はつけない。"""
    x, a, n = KASHI['prefs'][p['name']], KASHI['all'], p['name']

    def yen(v):  # 千円 → 「3兆7,174億円」
        v *= 1000
        return f'{v // 10**12}兆{round(v % 10**12 / 10**8):,}億円' if v >= 10**12 else f'{round(v / 10**8):,}億円' if v >= 10**9 else big(v)

    hito = lambda v, pop: f'約{v * 1000 / pop / 10000:,.0f}万円'
    d = lambda k: x[k] - x[k + '_prev']
    kawari = lambda k: f'{yen(abs(d(k)))}{"ふえました" if d(k) > 0 else "へりました"}'
    toku = (f'借金のうち約{x["tokubetsu"] / x["shakkin"] * 100:.0f}%({yen(x["tokubetsu"])})は、全国の県や市町村に国が配るお金が足りない分の一部を、{n}が借りてうめたものです。返すのは{n}ですが、返すためのお金は、国から配るお金の計算に足されます。'
            if x['tokubetsu'] else f'{n}には、足りないお金をうめるための特別な借金の残りがありません。')
    uchi = [(t, x[k] * 1000, yen(x[k])) for t, k in (('目的が決まっている', 'sonota'), ('お金が足りない年のため', 'zaisei'), ('借金を返すため', 'gensai')) if x[k]]
    return f'''<section id="kashi"><h2>{n}の借金と貯金</h2>
<p>2024年度の終わりに残っていた分です。</p>
<div class="duo"><div><p>借金の残り</p><p class="yen"><b>{yen(x["shakkin"])}</b><span>1人あたり{hito(x["shakkin"], x["pop"])}</span></p><p class="note">1年で{kawari("shakkin")}</p></div>
<div><p>貯金の残り</p><p class="yen"><b>{yen(x["chokin"])}</b><span>1人あたり{hito(x["chokin"], x["pop"])}</span></p><p class="note">1年で{kawari("chokin")}</p></div></div>
<p>47都道府県をまとめると、1人あたりの借金は{hito(a["shakkin"], a["pop"])}、貯金は{hito(a["chokin"], a["pop"])}です。</p>
<p>{toku}</p>
<h3>貯金の中身</h3>{bars(uchi)}
<p>借金は、道路や建物など、長く使う物を作るためにもします。何のために借りて、どう返すかは、知事が案を出して、議会が決めます。<a href="#senkyo">次の選挙を見る</a></p>
<p class="note">借金が多いだけで、悪いとは言えません。1人あたりは県どうしをくらべるための計算で、1人ずつが払う額ではありません。市や町の分と、県の水道や病院などの事業の分は入っていません。</p>
<p class="v23 note">満期にまとめて返すために減債基金に積んだ分は、返したものとして扱うため、地方債の残高にも基金の残高にも入っていません。</p>
{src("https://www.soumu.go.jp/menu_seisaku/hakusyo/chihou/r08data/2026data/r08czb01-02.html", "総務省 地方財政白書(借金の残り)")}
{src(KASHI["source"]["shakkin"], "総務省 借金の表(2024年度)")}{src(KASHI["source"]["chokin"], "総務省 貯金の表(2024年度)")}{src("https://www.soumu.go.jp/menu_seisaku/hakusyo/chihou/r08data/2026data/yougo.html", "総務省 言葉の説明")}</section>'''


def chiku(slug, n):
    fu = slug == 'fukuoka'
    ms, seats = (M, SEATS) if fu else (GK[slug]['members'], GK[slug]['seats'])
    assert not fu or sum(seats.values()) == 86, sum(seats.values())
    ds = {m['district'] for m in ms}
    assert ds <= set(seats), ds - set(seats)
    base = 'giin/' if fu else f'gikai/{slug}/'
    o = ''
    for d, k in seats.items():
        here = [m for m in ms if m['district'] == d]
        li = ''.join(f'<li><a href="{{r}}{base}{m["id"]}.html">{e(m["name"])}</a></li>' for m in here) or '<li>2026年12月の公式名簿には、この地区の議員が載っていません。</li>'
        less = f'<p class="note">いまは定数より{k - len(here)}人少なくなっています。</p>' if not fu and k > len(here) else ''
        o += f'<div class="dist" data-d="{e(d)}" hidden><h3>{e(d)}</h3><p>{"次の選挙でえらぶ人数" if fu else "いまの定数"}: <b>{k}人</b></p><p>いまの議員</p><ul class="names">{li}</ul>{less}' + (f'<p><a class="btn" href="{{r}}sagasu.html?p={slug}&amp;d={quote(d)}">この地区の議員が質問したこと</a></p>' if here and (fu or GK[slug]['questions']) else '') + '</div>'
    opt = ''.join(f'<option>{e(d)}</option>' for d in seats)
    note = f"""立候補する人は、告示の4月2日まで決まりません。いまの議員が次も出るとは限りません。{src(GIKAI + '/site/oshirase/senkyokutoteisuu.html', '選挙区と定数')}""" if fu else f'選挙区と定数は、次の選挙までに変わることがあります。いまの議員が次も出るとは限りません。{src(GIKAIS[slug]["zone"], "公式の選挙区別の名簿")}'
    go = '' if fu else f'<p><a class="btn" href="{{r}}gikai/{slug}/index.html">{n}議会の議員をぜんぶ見る</a></p>'
    kako = '' if fu or not GIKAIS[slug].get('note') else f'<p class="story">{e(GIKAIS[slug]["note"])}</p>'
    return f"""<section id="chiku"><h2>{n}の、あなたの地区</h2>{kako}<div class="find"><label>住んでいる地区<select id="ds"><option value="">えらんでください</option>{opt}</select></label></div><div id="dl">{o}</div>
<p class="note">{note}</p>{go}</section>"""


def shinchaku():
    news = ''.join(f'<li><span class="when">{jd(x["date"])}</span> {src(x["url"], x["title"])}{f"<br>{e(AI[x['url']])}" if x["url"] in AI else ""}</li>' for x in UP['items'][:6])
    chk = f'<p class="note">最後に公式ページを確かめた日: {jd(UP["checked"])}</p>' if UP.get('checked') else ''
    return f"""<section><h2>福岡県議会の新しい公式資料</h2>{f'<ul class="news">{news}</ul>' if news else '<p>前回たしかめたときから、新しい資料は見つかっていません。</p>'}{chk}</section>"""


def want():
    """何を知りたいかをえらぶと、行き先の質問が出る。JavaScript が無いときは全部出しておく。"""
    b = ''.join(f'<button type="button" aria-expanded="false" aria-controls="w-{k}">{WART[k]}<b>{t}</b><span>{d}</span></button>' for k, t, d, _ in WANT)
    z = '<p>いちばん気になるのは?</p><ul class="zt">' + ''.join(f'<li><a href="{{r}}zei/index.html#{ak}"><span>{an}</span></a></li>' for ak, an, _, _ in TREE) + f'</ul><p>答えていくと、{sum(1 for _ in topics())}の話から近いものが出ます。</p>'
    p = ''.join(f'<section class="wp" id="w-{k}"><h2>{t}</h2>{z if k == "okane" else ""}<ul>' + ''.join(f'<li><a href="{{r}}{h}"><span>{q}</span></a></li>' for h, q in a) + '</ul></section>' for k, t, _, a in WANT)
    return f'<div class="want">{b}</div><div id="wps">{p}</div>'


def home():
    vs = [v for v in VOICES if v['id'] != 'fukuoka']
    body = f"""<section class="hero"><div>
<p class="catch">「どうせ変わらない」を、たしかめに行こう。</p>
<h1>何を知りたい?</h1>
{want()}
{lv('あなたが払った税金は、何に使われたのか。だれが決めたのか。声を出したら、何が変わったのか。',
    '47都道府県と国の税金の使い道、選挙、議会の公開度を、公式資料から集めました。',
    '47都道府県の決算と議会選挙、議会の公開度、国の事業5,826件を、公式資料へのリンクつきで構造化しています。')}</div>
{HERO}</section>
<section class="sumup"><div><h2>都道府県が1万円を使うと</h2>{lv('学校、福祉、道路、警察。47都道府県が1年に使った約58兆円を、1万円のレシートに縮めました。あなたの県のレシートもあります。', f'47都道府県の2024年度の歳出は、合計{KA["total"] * 1000:,}円です。都道府県どうしや市町村とのお金のやりとりも入っています。')}{src(KEN['source']['money'], '総務省 2024年度の決算')}<p><a class="btn" href="{{r}}ken/index.html">自分の県のレシートを見る</a></p></div>
<div class="receipt total">{kreceipt(KA, '47都道府県')}</div></section>

<section class="belief"><h2>「自分の行動で、国や社会を変えられる」と思う17〜19歳</h2>
{bars([(n, v, str(v)) for n, v in BELIEF], '%', '日本')}
{lv('日本は6つの国でいちばん低い数字でした。それでも、半分より多くの人が「変えられる」と答えています。',
    '日本財団が2026年2月に6か国の17〜19歳、各1,000人に聞いた結果です。日本は6か国で最も低い一方、半数を超えています。')}
{src(BELIEF_SRC, '日本財団 18歳意識調査 第78回(16ページ)')}</section>

<section><h2>声が、議会を動かしたこと</h2>
<div class="three">{''.join(f'<article class="voice">{SPOT[v["id"]]}<p class="who">{e(v["who"])}</p><h3><a href="{{r}}koe.html#{v["id"]}">{e(v["head"])}</a></h3><p>{e(v["short"])}</p></article>' for v in vs)}
<article class="voice">{SPOT["fukuoka"]}<p class="who">あなたの町</p><h3><a href="{{r}}onegai.html">3つの質問で、お願いの文を作る</a></h3><p>議会へのお願いに、年齢の決まりはありません。1人でも出せます。</p></article></div></section>

<section class="act"><h2>30秒でできること</h2><ul class="acts">
<li>{ACT[0]}<h3>投票日をカレンダーに入れる</h3><p>2027年4月11日は都道府県など、25日は市や町などの選挙の日です。</p><a class="btn" href="{{r}}senkyo.ics" download>カレンダーに入れる</a></li>
<li>{ACT[1]}<h3>自分の県を見る</h3><p>お金の使い道、議会、次の投票日が分かります。</p>{pick('{r}')}</li>
<li>{ACT[2]}<h3>国のお金を、言葉でさがす</h3><p>「給食」「子育て」など、言葉で使い道をさがせます。</p><a class="btn" href="{{r}}kuni.html">さがす</a></li></ul></section>"""
    page('index.html', SITE, 'あなたの税金が何に使われ、だれが決めたのか。47都道府県と国の、やさしいお金と選挙の記録。', body, cls='home')


def kaigai():
    ts = sorted(T, key=lambda t: t['start'], reverse=True)
    ppl = sum((t['public'] or 0) + (t['nstaff'] or 0) for t in PAID)
    over = [t for t in T if maxratio(t) > 1.049]
    withh = [t for t in T if maxratio(t) > 0]
    rows = ''.join(f'''<tr data-y="{t["start"][:4]}"><th scope="row"><a href="{t["id"]}.html">{e(t["dest"])}</a><small>{jd(t["start"])}</small></th>
<td class="n">{f'{t["total"] * 1000:,}' if t["total"] else "記載なし"}</td><td class="n">{f'{t["public"]}＋{t["nstaff"]}' if t["public"] else "―"}</td><td class="n">{f'{maxratio(t):.1f}倍' if maxratio(t) else "―"}</td><td>{e('、'.join(deals(t)) or '意見交換・視察')}</td></tr>''' for t in ts)
    first = [t for t in PAID if t['first']]
    under = [t for t in first if t['first'] < 1000]
    body = f'''<h1>福岡県議会の海外活動に使ったお金</h1>
{lv(f'福岡県議会は2023年8月からの約2年8か月で、海外へ24回行きました。金額が分かる23回分で{man(SUM)}です。福岡県の人口(約510万人)で割ると、1人あたり約{round(SUM * 1000 / 5.1e6)}円になります。',
    f'2023年8月から2026年4月までの24件のうち、金額が公開されている23件の合計は{SUM * 1000:,}円です。県民1人あたりでは約{round(SUM * 1000 / 5.1e6)}円(人口約510万人で計算)。1回あたりの平均は{man(SUM / len(PAID))}です。',
    f'23件の合計{SUM * 1000:,}円の内訳は、議員旅費{sum(t["giin"] for t in PAID) * 1000:,}円、職員旅費{sum(t["staff"] for t in PAID) * 1000:,}円、委託費{sum(t["itaku"] for t in PAID) * 1000:,}円です。元資料は千円単位のため、内訳の合計と総額は最大2千円ずれます。公費の対象は延べ{ppl}人です。', cls='lead')}
<div class="ask"><h2>読むときに知っておきたいこと</h2><ul>
<li>{lv('海外へ行くこと自体が悪いわけではありません。大事なのは「何のために行き、何が残ったか」です。', '海外活動そのものの良し悪しは、このサイトでは判定しません。目的・金額・残ったことを並べて出します。', tag='span')}</li>
<li>{lv('泊まるお金には県の「基準額」があります。24回のうち' + str(len(over)) + '回で、だれかの部屋代が基準をこえました。', f'宿泊費が書かれた{len(withh)}件のうち{len(over)}件で、基準額を超える部屋がありました。議会は「人事課と協議の上で調整した」と説明しています。', tag='span')} {src(GIKAI + '/site/diplomacy/faq.html', '議会のQ&A')}</li>
<li>{lv('名前がのっている人が、みんな税金で行ったわけではありません。自分のお金や政務活動費で参加した人もいます。', '報告書の「参加者」には、公費対象者のほか、個人負担や政務活動費で参加した議員が含まれます。だれが公費かは、公開資料からは分かりません。', tag='span')}</li>
<li class="v23">共同通信の調査(2026年11月3日の報道)では、福岡県議会の海外視察は2024〜25年度の2年間で4回・約6,100万円でした。このページより少ないのは、友好都市との交流や式典が主な目的の訪問を、調査では数えていないためです。</li>
<li class="v23">委託の最初の契約額が分かる{len(first)}件のうち{len(under)}件は、100万円未満で契約したあとに増額されています。議会は「仕様が直前まで決まらないため」と説明し、監査委員から予定価格の設定について注意を受けたと公表しています。 {src(GIKAI + '/site/diplomacy/faq-2.html', '議会のQ&A(委託)')}</li></ul></div>
<div class="scroll"><table class="list"><caption>海外活動24件(新しい順)</caption><thead><tr><th>行き先と出発日</th><th>合計(円)</th><th>公費の人数<br><small>議員＋職員</small></th><th>部屋代は基準の<br><small>差が最大の部屋</small></th><th>形に残ったこと</th></tr></thead><tbody>{rows}</tbody></table></div>
<section id="now"><h2>いま調べられていること</h2>
{lv('ここまでの数字は、議会が自分で公開した資料のものです。この数字が正しいかどうかも、いま調べられています。',
    '上の金額は議会の公開資料の数字です。これとは別に、金額の処理などに問題がなかったか、議会の百条委員会と、知事部局が置いた第三者委員会が調べています。')}
<ul><li>議会は2026年10月17日、百条委員会(強い調査権をもつ委員会)を置きました。調べるのは「議会役職の選任に係る金銭授受」と「海外活動に係る目的及び費用」です。12月18日までに8回開かれ、続けて21日と25日に証人から話を聞く予定が発表されています。 {src(GIKAI + '/site/topics/gaiyou081019.html', '議会の発表')}</li>
<li>報道では、議会事務局が旅行会社への委託費を水増しした文書を作り、高い部屋代などを隠していた疑いが伝えられています。結論はまだ出ていません。 {src('https://news.tnc.co.jp/news/articles/NID2026120833132', 'テレビ西日本 2026年12月8日')}</li>
<li>百条委員会の証人尋問は、12月18日の回からネットで中継されています。録画は終わってから2〜3営業日後に載ります。 {src('https://fukuoka-pref.stream.jfit.co.jp/', '県議会の中継ページ')}</li>
<li>百条委員会は、調べていることについての情報を、専用のフォームで受け付けています。 {src(GIKAI + '/site/topics/gaiyou081019.html', '受付フォームのある議会のページ')}</li>
<li>2024年1月のハワイ訪問中のゴルフも報じられています。このサイトは、調査の結果が出たらこのページを直します。</li></ul></section>
<section><h2>議会が決めようとしている新しいルール</h2>{rules()}</section>'''
    page('kaigai/index.html', '福岡県議会の海外活動に使ったお金', f'福岡県議会の海外活動24件。目的、金額、部屋代と基準額、残ったことを1件ずつ。合計{SUM * 1000:,}円。', body, og='og-kaigai.png')
    for i, t in enumerate(ts):
        n = (t['public'] or 0) + (t['nstaff'] or 0)
        ppl = ''.join(f'<li>{f"""<a href="{{r}}giin/{x["member"]}.html">{e(MB[x["member"]]["name"])}</a>""" if x['member'] else e(x['name'])}</li>' for x in t['named'])
        nolink = any(not x['member'] for x in t['named'])
        d = deals(t)
        same = [x for x in ts if x['country'] == t['country'] and x['id'] != t['id']]
        mr = maxratio(t)
        body = f'''<p class="crumb"><a href="index.html">海外活動</a></p><h1>{e(t["dest"])}<small>{jd(t["start"])}〜{jd(t["end"])}</small></h1>
<div class="split"><div>{receipt(t, '../', link=False, h='h2').replace(e(t['easy']), '税金の使い道')}
{src(t["cost"], "経費の内訳(PDF)") if t["cost"] else ""} {src(t["report"], "活動報告書(PDF)")}</div>
<div>{lv('何をした', '何のために', tag='h2')}{lv(e(t["easy"]) + '。', e(t["purpose"]) + '。')}
<h2>何が残った</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in t["left"])}</ul>
{lv('そのあと、くらしがどう良くなったのかは、まだこのサイトでは確かめられていません。' if d else '約束や決定の形では、報告書から見つけられませんでした。話し合いや見学が、あとでどう役立ったかも確かめられていません。',
    ('報告書に書かれた合意・決定です。その後の効果を示す資料は、このサイトではまだ確認していません。' if d else '合意・決定にあたる記述は、報告書から見つけられませんでした。その後の効果も未確認です。') + '見つけた方は「まちがいを知らせる」から教えてください。', cls='note')}
{f'<p>1人あたり{man(t["total"] / n)}(公費の議員{t["public"]}人と職員{t["nstaff"]}人で割った額)</p>' if t["total"] else ''}
{f'<p class="note">{e(t["note"])}。</p>' if t["note"] else ''}</div></div>
<section><h2>1泊の部屋代と、県の基準</h2>{hotelbars(t) or '<p>宿泊費は先方の負担、または資料に金額がありません。</p>'}
{lv('基準との差がいちばん大きい部屋は、基準の' + f'{mr:.1f}倍でした。' if mr > 1.049 else '', f'基準額は、この経費内訳に書かれた金額です。年度によって基準額そのものが変わっています。宿泊先: {e(t["hotelname"])}。') if mr else ''}</section>
<section class="v23"><h2>委託の契約</h2><p>{f'最初の契約額は{t["first"] * 1000:,}円、最終は{t["itaku"] * 1000:,}円でした。' if t["first"] else '最初の契約額は、公開資料に記載がありません。'}</p></section>
<section><h2>報告書に名前がある議員</h2><ul class="names">{ppl}</ul>
{f'<p>ほかに{t["others"]}人。報告書に名前は書かれていません。</p>' if t["others"] else ''}
<p class="note">名前がある人が全員、公費で参加したとは限りません。{"いまの公式名簿に名前がない人は、リンクなしで表示しています。" if nolink else ""}</p></section>
{f'<section><h2>同じ国へ行った、ほかの回</h2><div class="three">{"".join(receipt(x, "../") for x in same[:6])}</div></section>' if same else ''}
{f'<section><h2>もっと知るには</h2><p>議員ごとの金額、領収書、見積書は公開されていません。だれでも開示請求で見せてもらえるよう頼めます。</p><p><a class="btn" href="../kaiji.html#bun">請求文のひな形を見る</a></p></section>'}'''
        page(f'kaigai/{t["id"]}.html', f'{t["dest"]}訪問 {t["start"][:4]}年{int(t["start"][5:7])}月', f'{t["easy"]}。' + (f'合計{t["total"] * 1000:,}円。' if t['total'] else ''), body, og=f't-{t["id"]}.png')


def rules():
    return f'''{lv('議会のチームが2026年10月に、海外へ行くときの新しいルール案を出しました。', '議会の「第2次議会改革プロジェクトチーム」が2026年10月16日の最終答申で、海外活動の基準を定めるよう提言しました。')}
<ul>{''.join(f'<li>{x}</li>' for x in RULES)}</ul>{src(GIKAI + '/uploaded/attachment/521.pdf', '最終答申(PDF)')}'''


def seimu():
    ys = ['R7', 'R6', 'R5', 'R5a', 'R4', 'R3']
    body = f'''<h1>福岡県議会の議員の活動費<small>政務活動費</small></h1>
{lv('議員には、お給料とは別に「調べものや活動に使うお金」が税金から出ます。福岡県議会では、グループ(会派)ごとに使い道を報告します。',
    '政務活動費は、調査研究や広報などのために会派へ渡されるお金です。使い残しは県に返します。',
    '収支報告書は手書きを含む画像PDFのため、人の目で書き写し、内訳の合計と残余を機械で検算しています。2024年度の合計は市民オンブズマンの集計と一致、2025年度は会派の訂正報告を反映したため23,480円の差があります。', cls='lead')}
<div class="ask"><p>{lv('このお金の領収書は、福岡県議会ではネットで見られません。議会の図書室まで行けば見られます。28の都府県は、ネットで見られます。',
    '福岡県議会の領収書はネット公開されておらず、議会図書室での閲覧に限られます。47都道府県議会のうち28はネットで公開しています。', tag='span')} <a href="{{r}}zenkoku.html">47都道府県をくらべる</a></p></div>'''
    for y in ys:
        L = [s for s in SM if s['year'] == y]
        inc = sum(s['income'] for s in L)
        sp = sum(s['income'] - max(0, s['rest']) for s in L)
        ks = list(L[0]['items'])
        tot = sorted(((k, sum(s['items'][k] for s in L)) for k in ks), key=lambda x: -x[1])
        body += f'''<section><h2>{e(L[0]["label"])}</h2>
<p class="fig"><b>{sp:,}円</b>使った <span>渡されたお金 {inc:,}円</span></p>
{bars([(EASYITEM[k], v, big(v)) for k, v in tot])}
<details><summary>会派ごとに見る</summary><div class="scroll"><table class="list"><thead><tr><th>会派</th><th>渡された額</th><th>使った額</th><th>残り</th><th class="v23">いちばん多い使い道</th><th>資料</th></tr></thead><tbody>
{''.join(f'<tr><th scope="row">{e(s["group"])}</th><td class="n">{s["income"]:,}</td><td class="n">{s["total"]:,}</td><td class="n">{s["rest"]:,}</td><td class="v23">{e(max(s["items"], key=s["items"].get))} {max(s["items"].values()) / s["total"] * 100:.0f}%</td><td>{src(s["url"], "PDF")}</td></tr>' for s in L)}</tbody></table></div><p class="note">残りがマイナスの会派は、渡された額より多く使っています。人数の多い会派ほど、渡される額も大きくなります。</p></details></section>'''
    body += '<section><h2>議長のおつきあいのお金</h2><p>記念品や名刺、お悔やみなどに使う「議長交際費」は、1件ずつ公開されています。</p><p><a class="btn" href="kousai.html">議長交際費を見る</a></p></section>'
    page('seimu.html', '議員の活動費(政務活動費)', '福岡県議会の会派が受け取った政務活動費と、その使い道。2021年度から2025年度までを会派ごとに。', body)


def kousai():
    K = load('kousai.json')
    n = sum(len(k['items']) for k in K)
    tot, hid, hn = sum(k['total'] for k in K), sum(k['hidden_yen'] for k in K), sum(k['hidden_count'] for k in K)
    by = {}
    for k in K:
        for x in k['items']:
            if x['yen'] is not None:
                by[x['kind']] = by.get(x['kind'], 0) + x['yen']
    rows = [('記念品(1つずつの金額なし)', hid, big(hid))] + [(a, v, big(v)) for a, v in by.items()]
    rows.sort(key=lambda r: -r[1])
    months = ''
    for k in K:
        y, m = k['month'].split('-')
        months += f'''<details><summary>{y}年{int(m)}月 {k["total"]:,}円</summary><div class="scroll"><table class="list"><thead><tr><th>内容</th><th>金額(円)</th><th class="v23">種類</th></tr></thead><tbody>''' + ''.join(
            f'<tr><td>{e(x["what"])}<br><small>{int(x["date"][5:7])}月{int(x["date"][8:])}日 {e(x["by"])}</small></td><td class="n">{f"""{x["yen"]:,}""" if x["yen"] is not None else "記載なし"}</td><td class="v23">{e(x["kind"])}</td></tr>' for x in k['items']) + f'</tbody></table></div>{src(k["url"], "公式ページ")}</details>'
    body = f'''<h1>福岡県議会の議長のおつきあいのお金<small>議長交際費</small></h1>
{lv(f'お客さんへの記念品、名刺、お祝いやお悔やみに使うお金です。2025年4月から2026年11月までの20か月で{tot:,}円でした。', f'議長・副議長が議会を代表して行う交際の経費です。2025年4月から2026年11月までの{len(K)}か月、{n}件で{tot:,}円です。', cls='lead')}
{bars(rows)}
<div class="ask"><p>{lv(f'外国のお客さんなどへ渡した記念品{hn}件は、1つずつの金額が書かれていません。月の合計から引き算すると、全部で{hid:,}円になります。', f'記念品{hn}件は、公式ページの金額の欄が「-」です。月の合計から他の支出を引いた{hid:,}円が、その合計にあたると考えられます。', tag='span')}</p></div>
<section><h2>月ごとに見る</h2>{months}<p class="note">お悔やみやお見舞いは、個人や家族のことが分かるため、相手と内容を省いています。全{len(K)}か月で、公式ページの件数と合計が、このサイトの記録と合うことを確かめました。</p></section>'''
    page('kousai.html', '議長のおつきあいのお金(議長交際費)', f'福岡県議会の議長交際費。20か月で{tot:,}円、何に使ったかを1件ずつ。', body)


def post(p):
    c = next((c for c in IINKAI if p.replace('人材育成', '人財育成').startswith(c)), None)  # 名簿に表記ゆれがある
    return f'<a href="{{r}}iinkai/{IINKAI[c][0]}.html">{e(p)}</a>' if c else e(p)


def giin():
    gs = sorted({m['group'] for m in M}, key=lambda g: (-sum(m['group'] == g for m in M), g))
    nq = {m['id']: [q for q in Q if q['member'] == m['id']] for m in M}
    nt = {m['id']: [t for t in T if any(x['member'] == m['id'] for x in t['named'])] for m in M}
    cards = ''.join(f'''<li data-s="{e(m["name"].replace(" ", "") + m["kana"].replace(" ", "") + m["district"] + m["group"])}" data-g="{e(m["group"])}"><a href="{m["id"]}.html"><b>{e(m["name"])}</b><small>{e(m["kana"])}</small></a><span>{e(m["district"])}</span><span>{e(m["group"])}</span></li>''' for m in M)
    body = f'''<h1>福岡県議会の議員をさがす</h1>
{lv(f'福岡県議会の議員{len(M)}人です。何を質問したか、どこへ行ったかが見られます。点数や順位はつけません。会派は、議会でいっしょに動くグループです。', f'公式名簿の{len(M)}人を五十音順で並べています。活動の記録だけを出し、評価や順位づけ、特定の人のおすすめはしません。', cls='lead')}
<div class="find"><label>名前・地区<input id="gs" type="search" placeholder="例: 久留米"></label><label>会派<select id="gg"><option value="">すべて</option>{''.join(f'<option>{e(g)}</option>' for g in gs)}</select></label><p id="gc" role="status">{len(M)}人</p></div>
<p><a class="btn" href="{{r}}iinkai/index.html">委員会で話し合ったことを見る</a></p><ul class="people" id="gl" data-n="30">{cards}</ul><p><button type="button" class="btn" id="gm" hidden>もっと見る</button></p><p class="note">名簿は2026年12月に確認しました。{src(GIKAI + '/site/giin/all.html', '公式の議員一覧')}</p>'''
    page('giin/index.html', '福岡県議会の議員をさがす', f'福岡県議会の議員{len(M)}人の質問と活動の記録。評価や順位はつけません。', body)
    s7 = {s['group']: s for s in SM if s['year'] == 'R7'}
    for m in M:
        g = s7.get(m['group'])
        qs, ts = nq[m['id']], sorted(nt[m['id']], key=lambda t: t['start'], reverse=True)
        body = f'''<p class="crumb"><a href="index.html">議員をさがす</a></p><h1>{e(m["name"])}<small>{e(m["kana"])}</small></h1>
<dl class="facts"><div><dt>選ばれた地区</dt><dd>{e(m["district"])}</dd></div><div><dt>会派</dt><dd>{e(m["group"])}</dd></div><div><dt>当選</dt><dd>{m["terms"]}回</dd></div><div><dt>委員会など</dt><dd>{"、".join(post(p) for p in m["posts"]) or "記載なし"}</dd></div></dl>{src(m["url"], "公式プロフィール")}
<section><h2>議会で質問したこと</h2>{f'<p>2023年6月から2026年12月までに{len(qs)}回。</p><p class="note">質問の題名は、議会の公式の言葉のままです。</p>' + qlist(qs) if qs else '<p>2023年6月から2026年12月までの代表質問・一般質問の一覧に、名前は見つかりませんでした。</p>'}
{lv('質問の回数が少なくても、仕事をしていないとは言えません。委員会での仕事や、議長の役目などは、ここに入っていません。', '質問の回数は、会派の人数や役職で変わります。委員会での質疑はここに含まれていません。議長は通常、質問をしません。', cls='note')}</section>
<section><h2>海外活動の報告書にある名前</h2>{f'<ul class="trips">{"".join(f"""<li><a href="{{r}}kaigai/{t["id"]}.html">{e(t["dest"])}</a> {t["start"][:4]}年{int(t["start"][5:7])}月</li>""" for t in ts)}</ul><p class="note">公費で参加したかどうかは、報告書からは分かりません。</p>' if ts else '<p>24件の報告書に、名前は見つかりませんでした。「その他何人」とだけ書かれた報告書もあるため、参加していないとは言い切れません。</p>'}</section>
<section><h2>お金</h2><p>議員1人ずつの金額は、ネットでは公開されていません。</p>{f'<p>会派「{e(m["group"])}」は2025年度に、政務活動費を{g["total"]:,}円使いました。 {src(g["url"], "収支報告書(PDF)")}</p>' if g else '<p>いまの会派と同じ名前の収支報告書は、2025年度分に見つかりませんでした。</p>'}</section>
<section><h2>賛成したか、反対したか</h2><p>福岡県議会の採決結果のページには、議案ごとの結果だけがあり、議員ごとの賛否は載っていません。</p>{src(GIKAI + '/site/honkaigi/saiketsu-0812.html', '採決結果(2026年12月)')}</section>
<section><h2>ご本人・事務所の方へ</h2><p>まちがいの訂正と反論を受け付けます。反論はこのページに載せます。<a href="{{r}}about.html#fix">知らせ方を見る</a></p></section>'''
        page(f'giin/{m["id"]}.html', f'{m["name"].replace(" ", "")}議員の記録', f'福岡県議会 {m["district"]}選出、{m["name"].replace(" ", "")}議員の質問と活動の記録。', body)


def gikai():
    """福岡県のほかの議会の、議員の一覧と1人ずつのページ。"""
    for slug, d in GK.items():
        n, g = next(p['name'] for p in KP if p['slug'] == slug), GIKAIS[slug]
        ms, qs = sorted(d['members'], key=lambda m: m['kana']), d['questions']
        gs = sorted({m['group'] for m in ms}, key=lambda x: (-sum(m['group'] == x for m in ms), x))
        cards = ''.join(f'''<li data-s="{e(m["name"].replace(" ", "") + m["kana"].replace(" ", "") + m["district"] + m["group"])}" data-g="{e(m["group"])}"><a href="{m["id"]}.html"><b>{e(m["name"])}</b><small>{e(m["kana"])}</small></a><span>{e(m["district"])}</span><span>{e(m["group"])}</span></li>''' for m in ms)
        body = f'''<p class="crumb"><a href="{{r}}ken/{slug}.html">{n}</a></p><h1>{n}議会の議員をさがす</h1>
{lv(f'{n}議会の議員{len(ms)}人です。{"議会で何を質問したかが見られます。" if qs else "選ばれた地区と会派が見られます。"}点数や順位はつけません。会派は、議会でいっしょに動くグループです。', f'公式名簿の{len(ms)}人を五十音順で並べています。評価や順位づけ、特定の人のおすすめはしません。', cls='lead')}
{f'<p class="story">{e(g["note"])}</p>' if g.get('note') else ''}
<div class="find"><label>名前・地区<input id="gs" type="search" placeholder="例: {e(g["ex"])}"></label><label>会派<select id="gg"><option value="">すべて</option>{''.join(f'<option>{e(x)}</option>' for x in gs)}</select></label><p id="gc" role="status">{len(ms)}人</p></div>
{f'<p><a class="btn" href="{{r}}sagasu.html?p={slug}">質問を言葉でさがす</a></p>' if qs else ''}
<ul class="people" id="gl" data-n="30">{cards}</ul><p><button type="button" class="btn" id="gm" hidden>もっと見る</button></p><p class="note">名簿は{jd(g.get('asof', '2026-12-24'))}に確認しました。{src(g["list"], '公式の議員一覧')}</p>
<section><h2>{"質問の集め方" if qs else "質問について"}</h2><p>{g["how"]}</p></section>'''
        page(f'gikai/{slug}/index.html', f'{n}議会の議員をさがす', f'{n}議会の議員{len(ms)}人の{"質問したこと" if qs else "地区と会派"}。評価や順位はつけません。', body)
        for m in ms:
            mq = [q for q in qs if q['member'] == m['id']]
            nm = m['name'].replace(' ', '')
            body = f'''<p class="crumb"><a href="index.html">{n}議会の議員をさがす</a></p><h1>{e(m["name"])}<small>{e(m["kana"])}</small></h1>
{f'<p class="story">{e(g["note"])}</p>' if g.get('note') else ''}<dl class="facts"><div><dt>選ばれた地区</dt><dd>{e(m["district"])}</dd></div><div><dt>会派</dt><dd>{e(m["group"])}</dd></div>{f'<div><dt>当選</dt><dd>{m["terms"]}{g["unit"]}</dd></div>' if m["terms"] else ''}<div><dt>委員会など</dt><dd>{e("、".join(m["posts"])) or "記載なし"}</dd></div></dl>{src(m["url"], "公式の議員一覧" if m["url"] in (g["list"], g["zone"]) else "公式プロフィール")}
<section><h2>議会で質問したこと</h2>{f'<p>{g["span"]}の一覧に{len(mq)}回。</p><p class="note">質問の題名は、議会の公式の言葉のままです。「疑惑」などの言葉があっても、事実と決まったわけではありません。</p>' + qlist(mq) if mq else f'<p>{g["span"]}の代表質問・一般質問の一覧に、名前は見つかりませんでした。</p>' if qs else f'<p>{n}の質問は、まだ集めていません。</p><p class="note">{g["how"]}</p>'}
{lv('質問の回数が少なくても、仕事をしていないとは言えません。委員会での仕事や、議長の役目などは、ここに入っていません。', '質問の回数は、会派の人数や役職、議員になった時期で変わります。委員会での質疑はここに含まれていません。', cls='note') if qs else ''}<p class="note">{g["limit"]}</p></section>
<section><h2>ご本人・事務所の方へ</h2><p>まちがいの訂正と反論を受け付けます。反論はこのページに載せます。<a href="{{r}}about.html#fix">知らせ方を見る</a></p></section>'''
            page(f'gikai/{slug}/{m["id"]}.html', f'{nm}議員の記録', f'{n}議会 {m["district"]}選出、{nm}議員の{"議会で質問したこと" if qs else "会派と委員会"}。', body)


def kengiin():
    """1人ずつのページがある都道府県議会の入口。地方ごと、番号順(特定の県を先にしない)。"""
    has = {p['name']: p['slug'] for p in KP if p['slug'] in GIKAIS}
    asked = {n for n, s in has.items() if s == 'fukuoka' or GK[s]['questions']}
    out = ''
    for area, names in CHIHO:
        li = ''.join(f'<li><a href="{{r}}{"giin" if has[n] == "fukuoka" else "gikai/" + has[n]}/index.html">{n}{"" if n in asked else "(名簿)"}</a></li>' for n in names.split() if n in has)
        out += f'<section><h2>{area}</h2><ul class="names">{li}</ul></section>'
    lack = '、'.join(p['name'] for p in KP if p['slug'] not in GIKAIS)
    body = f'''<h1>都道府県の議会の議員をさがす</h1>
{lv('自分の都道府県をえらんでください。議会の議員を、名前や地区でさがせます。「(名簿)」とある所は、まだ質問の題名がありません。', f'{len(has)}の都道府県の議員名簿と、そのうち{len(asked)}の代表質問・一般質問の題名を、公式サイトから集めました。委員会での質疑は含みません。')}
{out}
<p>{f"{lack}は、公式サイトが自動で読むことを断っているなどの理由で、まだありません。" if lack else ""}市や町や村の議会は、まだありません。</p>
<p><a class="btn" href="{{r}}ken/index.html">自分の県のお金と選挙を見る</a></p>'''
    page('kengiin.html', '都道府県の議会の議員をさがす', f'{len(has)}の都道府県の議会の議員を、名前や地区でさがせます。評価や順位はつけません。', body)


HI2 = f'''<ul class="acts"><li><h3>4月11日(日) 都道府県と、大きな市</h3><p>41の道府県で、議会の議員をえらびます。8つの道府県では知事の選挙も、大きな市(指定都市)では市長や議員の選挙もあります。上で自分の県をえらぶと分かります。</p><p>先に投票できるのは4月10日まで。始まる日は、知事が3月26日、大きな市の市長が3月29日、議員が4月3日です。</p></li><li><h3>4月25日(日) 市、東京の区、町、村</h3><p>市長や町長、議員をえらびます。小中学校の給食、校則、ごみなどを決める人たちです。この日に選挙がない所もあります。</p><p>先に投票できるのは4月24日まで。始まる日は、市と東京の区が4月19日、町と村が4月21日です。</p></li></ul>{src(KEN['source']['law'], '投票日を決めた法律(総務省)')}'''


def tohyo():
    blk = ''.join(f'<div class="dist" data-d="{p["slug"]}" hidden><h3>{p["name"]}</h3>{kotae(p)}<p><a class="btn" href="ken/{p["slug"]}.html{"#chiku" if p["slug"] in GIKAIS else ""}">{"自分の地区の議員を見る" if p["slug"] in GIKAIS else p["name"] + "のお金も見る"}</a></p></div>' for p in KP)
    body = f"""<h1>投票のしかた</h1>
{lv('2027年4月に、大きな投票の日が2回あります。18歳から投票できます。', '次の統一地方選挙は2027年4月です。都道府県と指定都市は4月11日(日)、そのほかの市区町村は4月25日(日)です。', cls='lead')}
<section id="jibun"><h2>あなたは、いつ、何をえらぶ?</h2><div class="find"><label>住んでいる都道府県<select id="ds" data-ken>{KOPT}</select></label></div><div id="dl">{blk}</div></section>
{HI2}
<p class="go"><a class="btn main" href="senkyo-0411.ics" download>4月11日をカレンダーに入れる</a><a class="btn main" href="senkyo-0425.ics" download>4月25日を入れる</a></p>
<p><b>候補者の名前が分かるのは、立候補を受けつける日からです。</b>知事は3月25日、大きな市の市長は3月28日、県の議員は4月2日、市と東京の区は4月18日、町と村は4月20日です。それまでは、いまの議員や、県のお金を見ておけます。</p>
<section id="hikkoshi"><h2>春に引っこす人へ</h2><p>県や市の選挙は、新しい町に住民票を移して<b>3か月以上</b>たった人が、その町で投票できます。<b>2月や3月に住民票を移すと、4月の選挙は、新しい町には間に合いません。</b>1月に移す人は、間に合うか、選挙管理委員会に聞いてください。</p><ul class="jb"><li><span>ほかの都道府県へ移った<br>前の県の知事や議会の選挙には、投票できなくなります。2月や3月に移ると、4月の県や市の選挙は、前の町でも新しい町でも投票できません</span></li><li><span>同じ県の中で、別の町へ移った<br>県の選挙は、前の町で投票できることがあります。県の中に住み続けていることを確かめられます。前の市や町の選挙には、投票できません</span></li><li><span>住民票を移していない<br>住民票の町の選挙です。はなれて住んでいるときは、下の不在者投票を使います。住んでいないと、投票できないとされることもあります</span></li></ul><p>引っこす前や後に、町の選挙管理委員会に聞くと安心です。</p>{src("https://laws.e-gov.go.jp/law/325AC1000000100#Mp-Ch_2-At_9", "公職選挙法9条")}{src("https://laws.e-gov.go.jp/law/325AC1000000100#Mp-Ch_4-At_21", "公職選挙法21条")}</section>
<section><h2>当日の流れ</h2><ol class="steps"><li><b>18歳になる人</b>4月11日の選挙は2009年4月12日まで、4月25日の選挙は2009年4月26日までに生まれた人が投票できます(投票日の次の日が18歳の誕生日の人まで)。{src("https://www.soumu.go.jp/senkyo/senkyo_s/naruhodo/naruhodo02.html", "総務省 選挙権")}</li><li><b>はがきを持つ</b>投票所入場券が届きます。なくしても、名前や住所を確認できれば投票できます。</li><li><b>投票所へ行く</b>場所は入場券に書いてあります。どの町で投票するかは、住民票で決まります。引っこした人や、引っこす人は、上の<a href="#hikkoshi">春に引っこす人へ</a>を見てください。{src("https://www.soumu.go.jp/senkyo/senkyo_s/naruhodo/naruhodo02.html", "総務省 投票できる人")}</li><li><b>名前を書いて入れる</b>受付で入場券を出して、投票用紙をもらいます。同じ日に選挙が2つ以上あるときは、選挙ごとに1枚ずつ書きます。候補者の名前は、書く場所に貼ってあります。国の選挙では、政党の名前などを書く紙も、もう1枚あります。自分で字を書くのがむずかしい人は、係の人に書いてもらえます(代理投票)。{src("https://www.soumu.go.jp/senkyo/senkyo_s/naruhodo/naruhodo04.html", "総務省 投票")}</li><li><b>書き方に気をつける</b>県や市の選挙では、候補者1人の名前だけを書きます。2人の名前や、応援の言葉などを書くと、無効になります。○をつける方式の所もあるので、投票所の案内を見てください。{src("https://laws.e-gov.go.jp/law/325AC1000000100#Mp-Ch_6-At_68", "公職選挙法68条")}</li><li><b>時間</b>朝7時から夜8時までです。早く閉まる所もあるので、入場券で確かめてください。{src("https://laws.e-gov.go.jp/law/325AC1000000100#Mp-Ch_6-At_40", "公職選挙法40条")}{src("https://www.soumu.go.jp/senkyo/senkyo_s/naruhodo/naruhodo04.html", "総務省 投票")}</li></ol>
<p>その日に行けない人は、先に投票できます(期日前投票)。役所などに作られる投票所に行きます。場所と時間は、入場券や、市区町村のサイトで見られます。学校や仕事、遊びの予定でも使えます。時間は、ふつう朝8時30分から夜8時までで、場所によってちがいます。</p>
<p><b>投票日には18歳でも、先に行く日にまだ17歳の人</b>は、期日前投票はできません。住民票の町の選挙管理委員会で、「不在者投票」をします。</p>
<p>仕事や旅行などで、住民票の町をはなれているときは、いまいる町で投票できます(不在者投票)。先に、住民票の町の選挙管理委員会に投票用紙をたのみます。郵便で時間がかかるので、早めにたのんでください。届いた紙には何も書かず、中の封筒は開けないで、そのまま持って行きます。投票日の前の日までに行きます。{src("https://www.soumu.go.jp/senkyo/senkyo_s/naruhodo/naruhodo05.html", "総務省 投票制度")}</p></section>
<section id="mayou"><h2>だれに入れるか迷ったら</h2><h3>いまできること</h3><ol class="steps"><li><b>気になることを1つ決める</b>学費、交通、子育てなど、自分に関係あることで大丈夫です。</li><li><b>自分の県のお金を見る</b><a href="ken/index.html">県のページ</a>で、何にいくら使っているかが分かります。</li><li><b>投票日をカレンダーに入れる</b><a href="senkyo.ics" download>カレンダーに入れる</a></li></ol><h3>選挙が始まったら</h3><ol class="steps"><li><b>「選挙公報」を読む</b>候補者が、自分の考えを書いた紙です。選挙が始まってから、家に届いたりネットに出たりします。「県や市の名前 選挙公報」でさがしてください。出していない所もあります。はじめて立候補する人の考えも分かります。</li></ol><h3>もっと調べたいとき</h3><ol class="steps"><li><b>国会や議会で話したことをさがす</b><a href="sagasu.html">言葉でさがすページ</a>で、国会での発言を見られます。<a href="kokkai/saiketsu.html">法律への賛成・反対</a>も見られます。<a href="kengiin.html">都道府県の議会の議員</a>の質問も見られます。</li><li><b>前の約束がどうなったかを見る</b><a href="koyaku.html">公約のページ</a>で、9つの党の、国の選挙の約束を見られます。</li></ol><p><b>いちばん考えが近い人に入れれば大丈夫です。</b>全部が同じ考えの人は、なかなかいません。1つ合えば十分な理由になります。</p>
<p class="note">このサイトは、特定の人や政党をすすめません。</p></section>
<section><h2>投票なしで決まる議席がある</h2>
{lv(f'2023年4月の41道府県では、{KA["of"]:,}議席のうち{KA["uncontested_seats"]}議席が、投票なしで決まりました。4つに1つです。立候補する人が少ないと、えらぶことができません。', f'2023年4月の41道府県議会議員選挙では、{KA["of"]:,}議席のうち{KA["uncontested_seats"]}議席({KA["uncontested_seats"] / KA["of"] * 100:.1f}%)が無投票でした。投票があった選挙区の投票率は、平均{KA["turnout"]}%です。')}{src(KEN['source']['muto'], '総務省 無投票の状況')}{src(KEN['source']['vote'], '総務省 投票結果')}</section>
<section><h2>国の選挙(衆議院と参議院)</h2><p>次の参議院の選挙は、2028年の夏の見こみです。衆議院は、日にちが決まっていません。</p><p class="go"><a class="btn" href="senkyo.html">国の選挙の話を見る</a><a class="btn" href="koyaku.html">政党の約束は守られた?</a></p></section>
<section><h2>同じ票数になったら、くじ引き</h2><p>最後の1席が同じ票数なら、くじで決めると法律で決まっています(公職選挙法95条2項)。1票の差は、くじを引かずにすむ差です。</p></section>"""
    page('tohyo.html', '投票のしかた', '2027年4月11日は41道府県の議会、25日は市区町村の選挙。都道府県ごとの投票日、投票率、投票の流れ。', body, og='og-tohyo.png')


def koe():
    body = f'''<h1>声が議会を動かしたこと</h1>
{lv('政治は、投票の日だけのものではありません。中学生や高校生のお願いが、議会を動かしたこともあります。', '投票以外にも、請願・陳情、開示請求、意見公募という手段があります。どれも年齢の制限なく使える制度です。', cls='lead')}
{''.join(f"""<article class="story" id="{v["id"]}"><p class="who">{e(v["who"])} {e(v["when"])}</p><h2>{e(v["head"])}</h2>{lv(e(v["easy"]), e(v["body"]))}<p class="note">{e(v["limit"])}</p>{src(v["url"], v["src"])}{src(*v["more"]) if v.get("more") else ""}</article>""" for v in VOICES)}
<section><h2>お願いは、認められている?</h2><p>たとえば福岡県議会では、2023年6月から{sum(x["kind"] == "請願" for x in load("kimatta.json")["items"])}件の請願が認められました。</p><p><a class="btn" href="kimatta.html">議会が決めたことを見る</a></p></section>
<section><h2>福岡県議会のルール案、中身はこう変わる</h2>{rules()}</section>
<section><h2>あなたにもできる3つ</h2><ol class="steps">
<li><b>議会にお願いする(請願・陳情)</b>「こうしてほしい」を紙に書いて議会に出します。請願は議員の紹介が必要で、陳情は1人で出せます。ネットから出せる議会もあります。<br><a class="btn" href="onegai.html">3つの質問で文を作る</a></li>
<li><b>資料を見せてもらう(開示請求)</b>都道府県や議会がもつ文書を請求できます。<a href="kaiji.html">やり方とひな形</a></li>
<li><b>人に話す</b>このページを1人に送るだけでも、知っている人が1人増えます。</li></ol></section>'''
    page('koe.html', '声が議会を動かしたこと', '中学生の陳情、高校生の請願、県議会の新しいルール案。声を出して動いた実例。', body, og='og-koe.png')


def kimatta():
    K = load('kimatta.json')
    I = K['items']
    n = {k: sum(x['kind'] == k for x in I) for k in ('意見書', '請願', '決議')}
    li = lambda k, ys='': ''.join(f'<li><span class="when">{jd(x["date"])}</span> {src(x["url"], x["title"])}</li>' for x in I if x['kind'] == k and x['date'].startswith(ys))
    yrs = sorted({x['date'][:4] for x in I if x['kind'] == '意見書'}, reverse=True)
    body = f'''<p class="crumb"><a href="koe.html">声が議会を動かしたこと</a></p><h1>福岡県議会が決めたこと</h1>
{lv(f'県議会が賛成した「国へのお願い」や、県民から出て認められたお願いの一覧です。2023年3月から{len(I)}件あります。', f'福岡県議会が2023年3月以降に可決した意見書{n["意見書"]}件、決議{n["決議"]}件と、採択した請願{n["請願"]}件です。題名から本文を読めます。', cls='lead')}
<section><h2>県民のお願いが認められた(請願) {n["請願"]}件</h2><ul class="kim">{li('請願')}</ul>
{lv('認められたあと、どこまで実現したかは、このサイトでは確かめていません。認められなかったお願いは、この一覧に入っていません。', '採択は議会が賛成したという意味で、実現を約束するものではありません。不採択の請願は、この一覧に含まれません。', cls='note')}<p><a class="btn main" href="onegai.html">自分のお願いを書いてみる</a></p></section>
<section><h2>国などへのお願い(意見書) {n["意見書"]}件</h2>{lv('県だけでは決められないことを、国などに「こうしてほしい」と伝える文です。', '意見書は、国会や関係する役所へ議会の意思を伝える文書です。国が従う義務はありません。')}
{''.join(f'<details{" open" if y == yrs[0] else ""}><summary>{y}年 {sum(x["kind"] == "意見書" and x["date"][:4] == y for x in I)}件</summary><ul class="kim">{li("意見書", y)}</ul></details>' for y in yrs)}</section>
<section><h2>議会の考えを示す(決議) {n["決議"]}件</h2><ul class="kim">{li('決議')}</ul><p class="note">このほかに、議員個人に対する決議が{K["omitted"]}件あります。題名に個人の名前が入るため、ここには載せていません。{src(GIKAI + '/site/honkaigi/kaketsu-08.html', '公式の一覧')}</p></section>'''
    page('kimatta.html', '福岡県議会が決めたこと', f'福岡県議会が賛成した意見書、決議、県民からの請願。2023年3月から{len(I)}件の一覧。', body)


def onegai():
    f = lambda i, l, ph, r: f'<label>{l}<textarea id="{i}" rows="{r}" placeholder="{ph}"></textarea></label>'
    body = f'''<p class="crumb"><a href="koe.html">声が議会を動かしたこと</a></p><h1>議会へのお願いを書く</h1>
{lv('質問に答えると、議会に出せるお願い(陳情)の文ができます。1人で出せて、議員の紹介はいりません。', '都道府県議会や市区町村議会あての陳情書の下書きを作ります。陳情は議員の紹介が不要です。', cls='lead')}
<form id="of" class="write"><label>どんなこと?<select id="ow"><option value="k">県のこと(県立高校、警察、大きな道路、大きな病院)</option><option value="s">市や町のこと(小中学校の給食、校則、ごみ、公園)</option></select></label><p class="note">年金、消費税、大学の学費の制度などは、国のことです。<a href="kokkai/index.html#seigan">国会へのお願いの出し方</a></p><label id="olk">どこの議会に出す?<select id="ok" data-ken>{KOPT}</select></label><label id="ols" hidden>市や町の名前<input id="oc" placeholder="例: みどり市"></label>{f('o1', '1. 何を、どうしてほしい?', '例: 高校生のバスと電車の通学定期代を助けてください', 3)}{f('o2', '2. いま、何に困っている?', '例: 定期代が高くて、行きたい高校をあきらめた友だちがいます', 4)}{f('o3', '3. そうなると、何が良くなる?', '例: 住む場所に関係なく、高校を選べるようになります', 3)}</form>
<section><h2>できた文</h2><pre id="ot"></pre><p class="ks" id="om" role="status"></p><button type="button" class="btn main" data-copy="ot">この文をコピー</button><p class="note">書いた文はこの画面の中だけにあり、どこにも送られず、保存もされません。画面を閉じると消えます。</p></section>
<section><h2>出し方</h2><ol class="steps"><li><b>紙にする</b>文を印刷するか、書き写します。日付、住所、名前を書き入れます。手書きでないといけないか、はんこが要るかは、議会ごとに違います。</li><li><b>締め切りをたしかめる</b>話し合ってもらえる会期ごとに、締め切りがあることがあります。</li><li><b>出す所をたしかめる</b>市や町のことは、「市の名前 議会 陳情」でさがすと、出し方が分かります。校則は、まず学校に話す方法もあります。</li><li><b>出し方をたしかめる</b>紙だけの議会も、ネットで出せる議会もあります。都道府県の議会は、下のリンクから見られます。<br><span class="ou"></span></li><li><b>議員が読む</b>どう扱うかは議会ごとにちがいます。委員会で話し合う議会も、写しを議員に配る議会もあります。</li></ol>
<p class="note">住所と名前が入った陳情書の写しが、議員に配られることがあります。18歳未満の人は、出す前に家の人や先生に話しておくと安心です。</p>{SGL}</section>
<section><h2>国に頼みたいとき</h2><p>年金、消費税、大学の学費の制度などは、国の仕事です。国会へのお願いは、出し方が少しちがいます。</p><p><a class="btn" href="kokkai/index.html#seigan">国会へのお願いの出し方</a></p></section>{SGJ}'''
    page('onegai.html', '議会へのお願いを書く', '質問に答えると、県や市町村の議会に出せる陳情の文ができます。1人で出せて、議員の紹介はいりません。', body)


def iinkai():
    I = load('iinkai.json')
    names = lambda c: [m for m in M if any(p.replace('人材育成', '人財育成').startswith(c) for p in m['posts'])]
    n = {k: sum(x['kind'] == k for x in I) for k in ('会議', '県内視察', '県外視察')}
    li = lambda cs: ''.join(f'<li><a href="{IINKAI[c][0]}.html"><b>{e(c)}</b></a><span>{e(IINKAI[c][1])}</span><span>議員{len(names(c))}人、2023年5月から会議{sum(x["committee"] == c and x["kind"] == "会議" for x in I)}回</span></li>' for c in cs)
    cs = list(IINKAI)
    assert {x['committee'] for x in I} == set(cs)
    body = f'''<h1>福岡県議会の委員会で話し合ったこと</h1>
{lv('議員は、学校、病院、道路などのテーマごとに分かれて、こまかい話し合いをします。県民から届いたお願いも、ここに回されます。', f'2023年5月からの会議{n["会議"]}回と視察{n["県内視察"] + n["県外視察"]}回の議題です。だれが何を発言したかは、公式の議題一覧には書かれていません。', cls='lead')}
<section><h2>いつもある8つの委員会</h2><ul class="people">{li(cs[:8])}</ul></section>
<section><h2>テーマを決めて調べる6つの委員会</h2><ul class="people">{li(cs[8:])}</ul></section>
<section><h2>見に行く、家で見る</h2><p>委員会も本会議も、だれでも見学できます。開会の1時間前から、先着順で券が配られます。本会議はネットの中継と録画でも見られます。</p>
<p>選挙前の最後の定例会は、2027年2月16日から3月18日までの予定(案)です。代表質問は2月22日・24日・25日、一般質問は3月1日から3日に組まれています。</p>
{src(GIKAI + '/site/oshirase/bouchou.html', '傍聴の案内')} {src('https://fukuoka-pref.stream.jfit.co.jp/', '中継と録画')} {src(GIKAI + '/site/honkaigi/gikainittei-0902.html', '2月定例会の日程(案)')}</section>
<section><h2>視察の費用は?</h2><p>委員会は2023年5月から、県外へ{n["県外視察"]}回、県内へ{n["県内視察"]}回の視察に行っています。議題の一覧には行き先だけがあり、費用と報告書は載っていません。<a href="{{r}}kaiji.html">資料を請求する方法</a></p></section>'''
    page('iinkai/index.html', '福岡県議会の委員会で話し合ったこと', f'福岡県議会の14の委員会の議題を、2023年5月から{len(I)}回分。', body)
    for c, (slug, easy) in IINKAI.items():
        X = [x for x in I if x['committee'] == c]
        out = ''
        for y in sorted({x['date'][:4] for x in X}, reverse=True):
            Y = [x for x in X if x['date'][:4] == y]
            out += f'<section><h2>{y}年</h2>' + ''.join(
                f'<details id="d{x["date"]}{"" if x["kind"] == "会議" else "s"}"{" open" if x is X[0] else ""}><summary>{jd(x["date"])}{"〜" + jd(x["until"]).split("年")[1] if x.get("until") else ""} {x["kind"]}</summary><ul class="sub lines">{"".join(f"<li>{e(i)}</li>" for i in x["items"])}</ul></details>' for x in Y) + '</section>'
        body = f'''<p class="crumb"><a href="index.html">委員会で話し合ったこと</a></p><h1>{e(c)}</h1><p class="lead">{e(easy)}について話し合う委員会です。</p>
<p>いまの議員: {"、".join(f"""<a href="{{r}}giin/{m['id']}.html">{e(m['name'].replace(' ', ''))}</a>""" for m in names(c))}</p>
<p class="note">議題は公式ページの文のままです。「採択」は賛成、「継続審査」は結論を先に延ばしたという意味です。</p>{out}
{" ".join(src(u, "公式の一覧 " + (f"{2018 + int(u[-7:-5])}年" if len({x["url"] for x in X}) > 1 else "")) for u in sorted({x["url"] for x in X}, reverse=True))}'''
        page(f'iinkai/{slug}.html', c + 'の議題', f'福岡県議会 {c}で話し合ったこと。{easy}。', body)


def shiryo(x):
    """みんなの資料の1件。"""
    place = '国' if x['pref'] == 'kuni' else next(p['name'] for p in KP if p['slug'] == x['pref'])
    fs = ''.join(f'<li><a href="{{r}}shiryo/{x["id"]}/{f}">文書{n}({f.rsplit(".", 1)[1].upper()})</a></li>' for n, f in enumerate(x['files'], 1))
    who = f'。送ってくれた人: {e(x["by"])}' if x.get('by') else ''
    return f'''<article class="story" id="{x["id"]}"><p class="who">{place} {e(x["org"])} {jd(x["decided"])}決定</p><h3>{e(x["title"])}</h3><p>{e(x["easy"])}</p><p class="v23">開示の区分: {e(x["result"])}。{e(x.get("redacted", ""))}{who}</p><details class="tmpl"><summary>請求した文</summary><p>{e(x["request"])}</p></details>{f'<ul>{fs}</ul>' if fs else ''}</article>'''


def kenshiryo(slug, n):
    """県のページに出す、開示請求の資料と、送ってほしいというお願い。"""
    xs = [x for x in load('library.json', []) if x['pref'] == slug]
    li = ''.join(f'<li><a href="{{r}}kaiji.html#{x["id"]}">{e(x["title"])}</a>({e(x["org"])})</li>' for x in xs)
    return f'''<section id="shiryo"><h2>{n}の、開示請求で分かった資料</h2>{f"<ul>{li}</ul>" if xs else "<p>まだありません。</p>"}<p>{n}や、中の市や町に資料を見せてもらった人は、送ってください。</p><p><a class="btn" href="{{r}}kaiji.html#okuru">資料を送る方法</a></p></section>'''


def kaiji():
    f = ''.join(f'''<details class="tmpl"><summary>{e(t["name"])}</summary><p>{e(t["why"])}</p><pre id="t{i}">{e(t["text"])}</pre><button type="button" class="btn" data-copy="t{i}">この文をコピー</button></details>''' for i, t in enumerate(TEMPLATES))
    kf = ''.join(f'''<details class="tmpl"><summary>{e(t["name"])}</summary><p>{e(t["why"])}</p><pre id="u{i}">{e(t["text"])}</pre><button type="button" class="btn" data-copy="u{i}">この文をコピー</button></details>''' for i, t in enumerate(KUNI))
    libs = sorted(load('library.json', []), key=lambda x: x['decided'], reverse=True)
    lib = ''.join(shiryo(x) for x in libs) or '<p>まだ1件もありません。最初の1件を送ってください。</p>'
    form = load('manual/shiryo_form.json', {}).get('url')
    okuru = f'<a class="btn main" href="{e(form)}" target="_blank" rel="noopener">ファイルを送る(Googleフォーム)</a>' if form else ''
    fnote = 'フォームで送った内容は、運営者だけが見ます。Googleへのログインが必要で、あなたの名前とメールアドレスが運営者に伝わります。' if form else ''
    gnote = '' if form else '渡し方は返信でお知らせします。'
    body = f'''<h1>資料を見せてもらう</h1>
{lv('国や県、議会の資料は、頼めば見せてもらえます。そのまま使える文を用意しました。受け取った資料を、みんなで見る場所も作っています。', '開示請求で得た文書は、請求した人の手元で止まりがちです。請求文、決定の内容、黒塗りの理由、要約をそろえて共有します。', cls='lead')}
<section id="kuni"><h2>国の仕事と会社のことを頼む</h2><p>国の役所の資料は、だれでも頼めます。「なぜこの会社に?」「値段はどう決めた?」と思ったら、下の文の( )をうめて使えます。</p>{kf}
<ol class="steps"><li><b>出す</b>その仕事をした役所(文部科学省など)の、情報公開の窓口に出します。どこに出すか分からないときは、案内所で聞けます。{src("https://www.soumu.go.jp/main_sosiki/gyoukan/kanri/jyohokokai/annaijo.html", "総務省 情報公開の案内所")}</li><li><b>はらう</b>文書1件につき、紙なら300円、ネットなら200円です。見るときやコピーにも、別にお金がかかります。{src('https://www.soumu.go.jp/main_sosiki/gyoukan/kanri/jyohokokai/tesuuryou.html', '総務省 手数料の表')}</li><li><b>待つ</b>30日以内に、見せるかどうかが決まります。むずかしいときは、のびることもあります。{src('https://laws.e-gov.go.jp/law/411AC0000000042', '情報公開の法律(3条、10条)')}</li></ol>
<p class="note">会社の秘密や個人のことは、黒くぬられることがあります。</p></section>
<section><h2>どの都道府県でも、頼める</h2><p>47都道府県のすべてに、資料を見せてもらうための条例があります。請求できる人、手数料、用紙は都道府県ごとにちがいます。都道府県の公式サイトで「情報公開」をさがしてください。</p><div class="find"><label>あなたの都道府県<select id="kk" data-ken>{KOPT}</select></label><p id="kkm" role="status"></p></div><p>下の文は、どこの県や市でも使えます。</p><pre id="dk">（知りたい仕事の名前）について、（　　　　）年度にいくら使い、どの会社や団体に頼んだかが分かる次の文書。
１　契約書及び仕様書
２　会社を選んだ方法と理由が分かる文書
３　支払った金額と、仕事の結果が分かる文書</pre><button type="button" class="btn" data-copy="dk">この文をコピー</button></section>
<section id="bun"><h2>例: 福岡県議会に頼む文</h2><details class="tmpl"><summary>開いて見る</summary><p>福岡県議会の海外活動について、いま公開されていない部分を頼む文です。</p>{f}</details></section>
<section><h2>頼み方(福岡県議会の場合)</h2><ol class="steps"><li><b>紙に書く</b>名前、住所、見たい資料を書きます。{src(GIKAI + '/site/oshirase/jouhoukoukai.html', '請求書の用紙')}</li><li><b>出す</b>議会事務局の窓口、郵送、ファクス、またはネットの「ふくおか電子申請サービス」で出します。</li><li><b>待つ</b>原則15日以内に、見せるかどうかの返事が来ます。</li><li><b>受け取る</b>コピーは1枚10円、カラーは30円です。</li></ol>
<p class="note v23">福岡県議会の非開示の理由には「議員個人及び会派の活動に関する情報」があります。見せない決定に納得できないときは、審査請求ができます。</p></section>
<section id="minna"><h2>みんなの資料</h2>{lib}</section>
<section id="okuru"><h2>受け取った資料を送ってください</h2><p>あなたの市や町、県に開示請求して受け取った資料を、このサイトでみんなに見られるようにします。</p>
<ol class="steps"><li><b>消す</b>あなたの名前と住所、ほかの人の住所・電話番号・口座・印鑑の跡があれば、黒くぬって消します。黒くぬってある所は、そのままにします。</li><li><b>知らせる</b>何を頼んで、どう決まり、何が分かったかを書きます。</li><li><b>確かめて載せる</b>運営者が中身を確かめてから載せます。載せられないときもあります。</li></ol>
<p class="go">{okuru}<a class="btn{'' if form else ' main'}" href="{REPO}/issues/new?template=kaiji.yml" target="_blank" rel="noopener">{'GitHubで知らせる' if form else '資料があることを知らせる(GitHub)'}</a></p>
<p class="note">{fnote}GitHubの投稿は、すぐに全員が見られます。文書のファイルは付けないでください。{gnote}</p>
<h3>載せられないもの</h3><ul><li>名前が分かる、公務員や議員ではない人の情報</li><li>会社が作った提案書や写真などを、まるごと写したもの(許可がないとき)。金額などの事実と、短い引用は載せられます</li><li>自分で請求したのではない、出どころが分からない資料</li></ul>
<p class="note v23">受け取った情報は、条例の目的に合わせて正しく使う決まりがあります(例: 福岡県情報公開条例4条)。</p></section>'''
    page('kaiji.html', '資料を見せてもらう', '国や県の資料を見せてもらう方法。そのまま使える文つき。', body)


def zenkoku():
    ps = sorted(PF['prefs'], key=lambda p: p['rank'])
    n = sum(p['receipt_net'] == 15 for p in ps)
    body = f'''<h1>47都道府県議会の公開度をくらべる</h1>
<p>議員は、給料とは別に「活動費」(政務活動費)を受け取ります。市民団体が、その使い方をどれだけ見せているかに点をつけました。</p>
{lv(f'議員の活動費の領収書を、ネットで見られるのは47のうち{n}です。あなたの県はどうですか。', f'市民団体が政務活動費の公開度を100点満点で採点した結果です。領収書をネットで全部見られるのは{n}都府県です。', cls='lead')}
<div class="find"><label>都道府県<select id="ps"><option value="">えらんでください</option>{''.join(f'<option value="{e(p["name"])}">{e(p["name"])}</option>' for p in sorted(PF['prefs'], key=lambda p: [q['name'] for q in KP].index(p['name'])))}</select></label><p id="pc" role="status"></p></div>
<p><a class="btn" href="#tanomu">自分の県の議会に、公開を頼む</a></p>
<div class="scroll"><table class="list" id="pt"><caption>公開度(100点満点)と、2024年度に活動費を使った割合</caption><thead><tr><th>順位</th><th>議会</th><th>点数</th><th>領収書のネット公開</th><th class="v23">使った額(2024年度)</th><th>活動費を使った割合</th></tr></thead><tbody>
{''.join(f'<tr data-p="{e(p["name"])}"><td>{p["rank"]}</td><th scope="row">{e(p["name"])}</th><td><div class="mini"><i style="width:calc((100% - 2.6em)*{p["score"] / 100})"></i><b>{p["score"]}</b></div></td><td>{ {15: "あり", 5: "一部", 0: "なし"}[p["receipt_net"]] }</td><td class="n v23">{p["fy2024"]["spent"]:,}円</td><td class="n">{p["fy2024"]["spent"] / p["fy2024"]["income"] * 100:.1f}%</td></tr>' for p in ps)}</tbody></table></div>
<p class="note">「使った割合」は高いほど悪い、低いほど良いという数字ではありません。点数は領収書、帳簿、報告書などの公開状況を足したものです。採点は市民団体によるもので、「一部」は5点の項目を指します。</p>{src(PF["source"], PF["source_name"])}
<section><h2>海外視察のルールも、県でちがう</h2>
{lv('議員1人が海外視察に使える旅費に「ここまで」という上限を決めている議会は、22あります。16の議会は、上限を決めずに行っていました。', '共同通信が47都道府県議会に聞いた結果です(2026年11月3日の報道)。上限の決め方は、任期あたりの総額と、1回ごとの額の2通りがあります。')}
{bars([('上限がある', 22, '22議会'), ('上限なしで視察した', 16, '16議会'), ('ルールはないが、視察もしていない', 8, '8議会'), ('確認できないと答えた', 1, '1議会')])}
<p>2024〜25年度の2年間では、29の議会が海外視察をして、合わせて約6億7,900万円の公費を使いました。いちばん多いのは愛知県議会の約1億1,800万円(4回)です。</p>
<p class="note">「上限なし」と「視察していない」は、2016年度からの10年間の話です。</p>
{src('https://kumanichi.com/articles/2053802', '共同通信 2026年11月3日(熊本日日新聞)')} {src('https://kumanichi.com/articles/2050385', '共同通信 2026年10月25日(熊本日日新聞)')}</section>
<section id="tanomu"><h2>自分の県の議会に、公開を頼む</h2><p>領収書をネットに出すかどうかは、議会が自分で決められます。えらんで、コピーして、提出先へ。3つの手順で頼めます。</p>
<div class="find"><label>1. 頼む議会<select id="tk" data-ken>{KOPT}</select></label></div><p id="tn" role="status"></p>
<h3>2. 文をコピーする</h3><pre id="cj">{e(CHINJO)}</pre><button type="button" class="btn" data-copy="cj">この文をコピー</button>
<h3>3. 提出先へ出す</h3><p><span class="ou">上で議会をえらぶと、提出先のリンクが出ます。</span></p><p class="note">持っていく、郵送、ネット。どれで出せるかと締め切りは議会ごとにちがい、公式の案内に書いてあります。</p>{SGL}</section>{SGJ}'''
    page('zenkoku.html', '47都道府県議会の公開度をくらべる', f'政務活動費の領収書をネットで見られる都道府県議会は{n}。公開度の順位と使った割合。', body)


def baito():
    """バイト代から税金と保険料はどうなるか。数字は data/manual/baito.json(一次資料で確かめたもの)。"""
    d = load('manual/baito.json')
    links = lambda a: ''.join(src(u, t) for u, t in a)
    ages = ''.join(f'<section class="story"><h3>{e(h)}</h3><ul class="sen">' + ''.join(f'<li><p><b>{y}万円</b>{e(w)}</p><p>{e(t)}</p></li>' for y, w, t in rows) + '</ul></section>' for h, rows in d['ages'])
    secs = ''.join(f'<details class="tmpl" id="{i}"><summary>{e(h)}</summary><ul>{"".join(f"<li>{e(x)}</li>" for x in lines)}</ul>{links(a)}</details>' for i, h, lines, a in d['sections'])
    body = f"""<h1>バイト代と税金</h1>
<p class="lead">いくらまで働くと、何が起きる? 2026年と2027年の、収入がバイト代などの給料だけの人の目安です。</p>
<div class="story"><h2>まず、親に聞いてください</h2><p>「うちは、会社の健康保険? 国民健康保険?」</p>
<p><b>会社の健康保険で、親の保険に入ったままでいたい人</b>は、これから1年にもらう見込みを、次の金額より少なくします。年れいは、その年の12月31日で見ます。</p>
<ul><li>18歳まで: <b>130万円</b>より少なく(月にならすと約10万8千円)</li><li>19〜22歳: <b>150万円</b>より少なく(月にならすと約12万5千円)</li></ul>
<p><b>国民健康保険の人</b>(親が自分で店をしている場合など)は、この線はありません。家族一人ひとりが加入者で、収入が増えると家の保険料が上がることがあります。</p>{links(d['kokuho_src'])}</div>
<p>自分の所得税は、線を超えた分にだけ少しかかります。たとえば178万円を10万円超えると、増える所得税は約5千円です。住民税や親の税金は、線を超えると一度に増えることがあります。</p>
<section><h2>やること3つ</h2><ol class="steps"><li><b>バイト先で「扶養控除等申告書」という紙を出す</b>2か所で働くときは、1か所だけに出します。</li><li><b>1年の合計を、給料の紙で確かめる</b>1月から12月までの分を足します。</li><li><b>年の途中でやめたら、「源泉徴収票」をもらう</b>税金が引かれていたら、戻ることがあります。</li></ol></section>
<section id="sen"><h2>ぜんぶの線</h2><p>年れいで、線がちがいます。</p>{ages}<p class="note">{e(d['ages_note'])}</p>{links(d['ages_src'])}</section>
<section><h2>もっと知りたいとき</h2>{secs}</section>
<section><h2>この線は、国会で決めています</h2><p>所得税の線は、2026年に法律が変わって上がりました。どこに線を引くかは、選挙で選んだ人たちが決めます。</p><p class="go"><a class="btn" href="senkyo.html#kawatta">前の選挙から変わったこと</a><a class="btn" href="tohyo.html">投票のしかた</a></p></section>
<p class="note">{jd(d['checked'])}に調べた目安です。家族の形や働き方で変わることがあります。税金は税務署や市役所の税の係、健康保険は親の会社の窓口で確かめられます。</p>"""
    page('baito.html', 'バイト代と税金', 'バイト代がいくらを超えると、住民税、所得税、親の健康保険と税金がどうなるか。2026年・2027年の目安と元の資料。', body)


def kuni():
    with open(f'{OUT}/data/rs/projects.json', encoding='utf-8') as f:
        P = {x[0]: x for x in json.load(f)['rows']}
    # やさしい説明があるページ。言葉さがしで先に出す
    tj = [[t[0], t[1], ''.join(x for x in re.split('(?<=。)', t[2]) if '下の' not in x), ATARASHII.get(t[0]) or '2025年度に約' + big(sum(P[i][3] for i, _ in t[3])), ' '.join([sn] + [n for _, n in t[3]] + [P[i][1] + P[i][5] for i, _ in t[3]])] for ak, an, q, sid, sn, ts, t in topics()]
    lw, seen = [], set()
    for p, b in [('b', b) for b in KK['bills']] + [('v', v) for v in KK['votes']]:
        t = ktitle(b)
        st = jotai(b) if p == 'b' else jotai_san(b)
        same = (b.get('about') or t, st)
        if t not in seen and same not in seen and b.get('easy'):
            seen.update((t, same))
            lw.append([p + b['id'], t, b.get('about', ''), st])
    TOP = {'2826': 'みんなが受け取る年金(基礎年金)', '2828': '会社などで働いた人の年金(厚生年金)', '2304': '会社で働く人の健康保険(協会けんぽ)', '2265': '病院のお金を、国が助ける分', '2711': '生活に困った人の暮らし(生活保護)', '2857': '介護', '2617': '仕事をやめた人へのお金など', '6494': '児童手当', '6486': '保育園や幼稚園', '2776': '障害のある人の暮らし', '1548': '公立の小中学校の先生の給料', '7629': '物価高の対策に、市や県へ'}
    body = f'''<h1>国のお金を、言葉でさがす</h1>
{lv(f'国の事業{RS["count"]:,}件から、言葉でさがせます。「奨学金」「給食」「地震」など、気になる言葉を入れてください。', f'国の行政事業レビュー(2026年度)に載った{RS["count"]:,}事業を検索できます。使った額は2025年度の執行額です。', cls='lead')}
<form class="find" id="rf"><label>さがす言葉<input id="rq" type="search" required placeholder="例: 奨学金"></label><button class="btn main">さがす</button></form><p class="chips">{"".join(f"""<button type="button" data-q="{w}">{w}</button>""" for w in KUNI_TOPICS)}</p><p class="note">国の資料には、桁のまちがいらしい金額もあります。とても大きい数字は、元の資料も見てください。</p><script type="application/json" id="lw">{json.dumps(lw, ensure_ascii=False).replace('<', chr(92) + 'u003c')}</script><script type="application/json" id="tj">{json.dumps(tj, ensure_ascii=False).replace('<', chr(92) + 'u003c')}</script><p id="bgo" class="go" hidden><a class="btn main" href="baito.html">バイト代と税金の話を見る</a></p><p id="rt" role="status"></p><ul class="acts" id="rk"></ul><div id="rw"></div><details class="tmpl" id="rd" hidden><summary>国の書類からさがした結果</summary><p class="note">ここは、国の書類の言葉のままです。</p><p id="rs" role="status"></p><div id="rl"></div></details>
<section><h2>とくに大きい使い道</h2>{bars([(TOP[t["id"]], t["spent"], big(t["spent"])) for t in RS["top"]])}
{lv('年金と医療が、とても大きいことが分かります。', '上位は年金・医療・介護などの社会保障給付です。国から特別会計や自治体へ渡すお金も含むため、事業どうしを足すと重なりが出ます。')}{src('https://rssystem.go.jp/', '行政事業レビュー見える化サイト')}</section>'''
    page('kuni.html', '国のお金を、言葉でさがす', f'国の事業{RS["count"]:,}件を言葉で検索。いくら使い、どこへ支払われたかを確認できます。', body)


KASHI = load('kashi.json')
CHIJI = load('manual/chiji.json')
SHI = load('shi.json')
OY, OK, SK, KY = load('manual/okane_yosan.json'), load('okane.json'), load('manual/senkyo.json'), load('manual/koyaku.json')
TR = load('manual/touron.json')['laws']
SE = load('seika.json')
TK, KO, KE, KL = load('manual/tenken.json'), load('manual/kouka.json'), load('keiyaku.json'), {'count': len(load('keiyaku_list.json')['rows'])}


def oku(v):
    """億円 → 「1兆7,897億円」"""
    c, o = divmod(v, 10000)
    return (f'{c:,}兆' if c else '') + (f'{o:,}億' if o or not c else '') + '円'


# 予算の行 → 去年までの使い方が分かるページ
OKZEI = {'公立の小中学校の先生の給料(国が出す分)': 'sensei', '学校の建物を直す、体育館にエアコンをつける': 'kousha', '高校の授業料の支援': 'koukou', '大学生の授業料を減らす、返さなくていい奨学金': 'daigaku', '国立大学の運営': 'kokuritsu', '研究者が自分でテーマを決める研究': 'kenkyu', '心の相談にのる人(スクールカウンセラーなど)': 'ijime',
         '年金のうち、国が税金などで出す分': 'nenkin', '生活に困った人の暮らしを支える(生活保護)': 'seikatsuhogo', '障害のある人の暮らしを支える': 'shougai', '会社が給料を上げやすくする支援': 'saitei', '子どもや若者の自殺を防ぐ': 'kodoku',
         '陸から船をねらう、遠くまで届くミサイル': 'missile', 'ネットの攻撃を、受ける前に止める': 'cyber', 'お米づくりの新しい支援': 'tanbo', '新しく農業を始める人を増やす': 'shinki'}


FUETA = [  # 2027年度の予算の案で、増えた額が大きい順(財務省の主要経費別の表)
    ('県や市町村にくばるお金', '約4.9兆円ふえる', '国の税金の決まった割合をくばるので、税金が増えると、これも増えます。'),
    ('自衛隊など、国を守るお金', '約4.4兆円ふえる', '新しい5年間の計画の1年目で、無人機やミサイルなどに力を入れます。'),
    ('急に必要になったときのお金(予備費)', '約3.5兆円ふえる', 'このうち3兆円は、物の値段が上がることなどにそなえる新しいお金です。'),
    ('昔の借金を返すお金と利子', '約3.4兆円ふえる', '増えた分のうち、約2.9兆円は利子です。'),
    ('年金、医療、介護、子育てなど', '約2.4兆円ふえる', '物の値段や給料が上がること、お年よりが増えること、新しい支援金などのためです。'),
]


def okane():
    pop = KA['pop']

    def row(x):
        n, v, d, note, orig, pdf = x
        sa = '新しく始まる' if d is None else '' if d == '' else '前の年度と同じ' if d == 0 else f'前の年度より{oku(abs(d))}{"多い" if d > 0 else "少ない"}'
        k = v * 10**8 / pop
        per = f'{k:,.0f}円' if k >= 10 else f'{k:.1f}円'
        return (f'<li{" class=ko" if n.startswith("└") else ""}><h3>{e(n.lstrip("└ "))}</h3><p class="yen"><b>{oku(v)}</b><span>1人あたり約{per}</span>{f"<span>{sa}</span>" if sa else ""}</p>'
                + (f'<p>{e(note)}</p>' if note else '') + ('<p><a href="keiyaku.html#ai">何に使い、だれが受け取る?</a></p>' if n == '学校でAIを安全に使う準備' else f'<p><a href="zei/{OKZEI[n]}.html">2025年度は、だれに渡った?</a></p>' if n in OKZEI else '') + f'<p class="v23 note">資料での名前: {e(orig)} {src(OY["source"] + pdf, "財務省の資料")}</p></li>')
    def tatamu(rs):
        c = next((i for i in range(5, len(rs)) if not rs[i][0].startswith('└')), len(rs))
        more = f'<details class="tmpl"><summary>この分野の、ほかの{len(rs) - c}件</summary><ul class="yl">{"".join(map(row, rs[c:]))}</ul></details>' if c < len(rs) else ''
        return f'<ul class="yl">{"".join(map(row, rs[:c]))}</ul>{more}'
    grp = ''.join(f'<section id="{g["id"]}"><h2>{g["name"]}</h2><p class="lead">{g["lead"]}</p>{tatamu(g["rows"])}'
                  + '<p class="v1">' + ''.join(src(OY['source'] + p, '財務省の資料' + (f'({i})' if n > 1 else '')) for n in [len({x[5] for x in g['rows']})] for i, p in enumerate(sorted({x[5] for x in g['rows']}), 1)) + '</p></section>' for g in OY['groups'])
    AD = {a['name']: a for a in OK['ad']}
    assert set(AD) == set(KOUKOKU)
    assert set(OKZEI) <= {x[0] for g in OY['groups'] for x in g['rows']}

    def job(a, i, w, t):
        ids = i.split('+')
        j = [x for x in a['jobs'] if x['id'] in ids and w in x['what']]
        assert {x['id'] for x in j} == set(ids), (a['name'], w)
        k = [v for v in KE['ad'] if v['co'] == a['name'] and v['id'] in ids and w in v['what']]
        ye = sum(v['y'] for v in k) or sum(x['yen'] for x in j)  # 契約ごとの額があれば、それを使う(仕事を取った会社のページと同じ額)
        return f'<li><span>{e(t)}</span><b>約{big(ye)}</b><small class="v3">{e(j[0]["who"])}「{e(j[0]["what"])}」({e(j[0]["how"])})</small></li>'
    ads = ''.join(f"""<li><h3>{e(n)}</h3><p class="yen"><b>約{big(a["pr"])}</b></p><ul class="jb">{"".join(job(a, *x) for x in KOUKOKU[n])}</ul>"""
                  + (f'<p class="note">このほかに、補助金を配る窓口の仕事が約{big(a["hojo"])}あります。</p>' if a['hojo'] > 10**9 else '') + '</li>' for n, a in AD.items())
    BG = {a['name']: a for a in OK['big']}
    co = lambda n: e(n.replace('株式会社', '').translate(str.maketrans('ＮＴＩＨ', 'NTIH')))
    mado = ''.join(f'<li><span>{co(n)}</span><b>約{big(next(j["yen"] for j in BG[n]["jobs"] if j["id"] == i))}</b><small>{t}</small></li>' for n, i, t in MADOGUCHI)
    bg = bars([(n.replace('株式会社', '').translate(str.maketrans('ＮＴＩＨ', 'NTIH')), a['total'], '約' + oku(round(a['total'] / 10**8))) for n, a in BG.items() if n in KAISHA])
    pr = sum(a['pr'] for a in AD.values())
    body = f"""<h1>税金は、だれに、いくら?</h1>
{lv('「教育に何兆円」だけでは、よく分かりません。先生の給料、学校のエアコン、広告の会社など、行き先ごとに見てみましょう。', '国の予算の案と、国が支払った相手の記録から、具体的な行き先を取り出しました。', cls='lead')}
<p class="chips"><a href="#zentai">全体</a>{"".join(f'<a href="#{g["id"]}">{g["name"]}</a>' for g in OY["groups"])}<a href="#koukoku">広告の会社</a><a href="#kaisha">たくさん受け取った会社</a></p>
<section id="zentai"><h2>国のお金の全体</h2><p class="lead">2027年度の予算の案は、合わせて{oku(OY["total"][0])}です。前の年度のはじめの予算より{oku(OY["total"][1])}多くなりました。</p>
<p>前は年の途中で足していたお金の一部を、はじめから入れたことも理由です。<span class="v23">途中で足した分も入れてくらべると、約25.2兆円(18%)の増加です。</span></p>
<h3>何が増えた?(多い順)</h3><ul class="jb">{"".join(f"<li><span>{a}</span><b>{b}</b><small>{c}</small></li>" for a, b, c in FUETA)}</ul>{src(OY["source"] + "03.pdf", "財務省の予算の表")}{src(OY["source"] + "01.pdf", "財務省の予算の説明")}
<h3>いまの予算と、借金</h3>
{bars([(n, v, f"約{v / 10000:.1f}兆円") for n, v, _ in OY["whole"]] + [("そのほか(学校、道路、農業、新しい産業など)", OY["total"][0] - sum(v for _, v, _ in OY["whole"]), f"約{(OY['total'][0] - sum(v for _, v, _ in OY['whole'])) / 10000:.1f}兆円")])}
<p>国は、昔の借金を返しながら、新しい借金もしています。</p><ul class="jb"><li><span>昔の借金を返すお金(利子も入る)</span><b>約34.7兆円</b></li><li><span>新しく借りるお金</span><b>約{OY["kari"] / 10000:.1f}兆円</b></li><li><span>残っている借金(2027年度の終わりの見こみ)</span><b>約1,177兆円</b></li></ul>
<p class="v23">新しい借金は、前の年度のはじめの予算より約9.9兆円増えます。途中で足した分も入れてくらべると、約1.8兆円へります。このほかに、新しい投資のための借金が約1.9兆円あります。</p>
{src(OY["source"] + "02.pdf", "財務省の資料")}{src(OY["source"] + "04.pdf", "財務省 借金の残り")}{src("https://www.mof.go.jp/jgbs/issuance_plan/fy2027/issuanceplan261225.pdf", "財務省 借金の計画")}
<p>国の公務員は約58.7万人で、給料などは合わせて約5.9兆円です。県や市町村の公務員は約234.4万人で、約25.1兆円です。学校の先生や警察官、消防士も入っています。{src(OY["source"] + "21.pdf", "財務省 公務員の人数と給料")}</p></section>
<p class="note">ここから4つは、2027年度(2027年4月から)の予算の案です。2026年12月25日に政府が決めました。これから国会で話し合うので、変わることがあります。1人あたりは、赤ちゃんからお年寄りまでの人数で割った金額です。</p>
{grp}
<section id="koukoku"><h2>広告の会社</h2>
<p class="lead">国は2025年度、広告の会社10社に、お知らせの仕事で約{big(pr)}を払いました。{src(OK["source"], "国の事業の公開サイト")}</p><p class="go"><a class="btn main" href="keiyaku.html#koukoku">どうやって、その会社に決まった?</a></p>
<ul class="yl">{ads}</ul>
<div class="story"><h3>「補助金を配る窓口」って?</h3><p>国の補助金は、申しこみの受け付けや支払いを、会社にまかせることがあります。そのお金は、いったん窓口の会社に渡り、ほとんどが家を建てた人や会社に配られます。</p><ul class="jb">{mado}</ul>
<p>だから「博報堂に1,000億円以上」と聞いても、全部が博報堂のもうけではありません。</p>
<h3>窓口の仕事には、いくらかかった?</h3><ul class="jb">{''.join(f'<li><span>{n}</span><b>{b / (a + b) * 100:.1f}%</b><small>{t}。配ったお金 {big(a)}、審査や電話受付など窓口の費用 {big(b)}</small></li>' for i, n, t in MADOHIYO for a, b in [KE["mado"][i]])}</ul>
<p>窓口の費用は、会社のもうけとは違います。働く人の給料や、ほかの会社に頼んだ分も入っています。博報堂の窓口の費用は、国の記録では分けて書かれていません。{src(KE["source"], "国の事業の公開サイト")}</p></div></section>
<section id="kaisha"><h2>国からたくさん受け取った会社</h2><p class="lead">上から10社です。飛行機や船など、自衛隊の仕事をする会社が多く入っています。</p>{bg}
<details><summary>それぞれ、何の仕事?</summary><ul class="jb">{"".join(f"<li><span>{co(n)}</span><small>{t}</small></li>" for n, t in KAISHA.items())}</ul></details>{src(OK["source"], "国の事業の公開サイト")}</section>
<section><h2>数字の見方</h2><ul><li>金額が多いことは、悪いことではありません。何に使い、どう役に立ったかが大事です。</li><li>会社に払ったお金は、仕事の名前から機械で分けた目安です。下請けの会社への支払いが、重なっていることもあります。</li><li>国の資料には、桁のまちがいらしい行がありました。1つの事業に使ったお金の10倍をこえる{len(OK["dropped"])}行は、計算に入れていません。</li><li>自衛隊の買い物は、何年かに分けて払う約束の金額です。</li></ul>
<p class="go"><a class="btn main" href="zei/index.html">質問に答えて、使い道をさがす</a><a class="btn" href="kuni.html">言葉でさがす</a><a class="btn" href="ken/index.html">自分の県のお金を見る</a></p></section>"""
    page('okane.html', '税金は、だれに、いくら?', '先生の給料を上げるのに679億円。広告の会社に何億円。国のお金の行き先を、具体的な金額で。', body)


def konm(n):
    """会社の名前を読みやすく。"""
    n = unicodedata.normalize('NFKC', n)
    if '共同' in n and re.search('共同(企業|事業)体|共同提案体', n):  # 工事の名前などを外して、組んだ会社だけを出す
        w = [x for x in re.sub(r'(特定)?(建設(工事)?)?\s*共同(企業体|事業体|提案体)|JV', ' ', n).split() if not re.search('工事$|業務|契約|代表|年度|支店$|館$|事業$', x)]
        return e(('・'.join(w) or 'いくつかの会社') + 'の共同チーム')
    n = {'間接補助事業者': '補助金を受け取った会社など', '求職者等': '仕事をさがす人など', '農業者等': '農家など', '業務委託先': '仕事を頼んだ先', '地方公共団体': '県や市町村'}.get(n, n)
    return e(re.sub('株式会社|合同会社|有限会社|特定非営利活動法人|(一般|公益)(社団|財団)法人|国立研究開発法人|独立行政法人', '', n).strip())


OUBO = {('6908', '博報堂'): '2社が応募。1社は書類の不備で外れ、残ったのは1社'}


def kisoi(h, n, r, how=''):
    """どうえらばれたかを、1文で。r=国が見こんだ上限の値段に対する割合。"""
    if h == 't':
        return '学校で使うとえらばれた教科書を、作った会社から国が買った'
    if h == 'z':
        return '会社をくらべず、相手を決めて頼んだ'
    if h == 'u':
        return '入札で決まらず、会社と話し合って決めた'
    if h == 'f':
        return '何年かにまたがる約束。えらび方は、この表にはのっていない' if '国庫債務' in how else 'えらび方は、記録にのっていない'
    t = {'n': '値段', 's': '値段と中身', 'k': '案の良さ', 'b': '条件'}[h]
    a = f'{n}社の中から、{t}でえらんだ' if n > 1 else '手をあげたのは1社だけ' if n == 1 else f'{t}でえらんだ(会社の数は記録なし)'
    if h not in 'ns' or not r or not 1 < r <= 100:
        return a
    return a + f'。値段は、国が決めた上限の{r:.1f}%' if 99.5 <= r < 100 else a + f'。値段は、国が決めた上限の{r:.0f}%'


def kisoi1(v):
    return kisoi(v['h'], v['n'], v['r'], v['how'])


def topics():
    for ak, an, q, ss in TREE:
        for i, (sn, ts) in enumerate(ss):
            for t in ts:
                yield ak, an, q, f'{ak}-{i}', sn, ts, t


def kazu(s):
    """「124885175人」→「約1億2,489万人」"""
    m = re.match(r'([\d.]+)(.*)', s)
    a, u = m[1], m[2].replace('㎥/日', 'トン').replace('GW', 'GW(ギガワット)').replace('㎡', '平方メートル')
    if '.' in a or len(a) < 5:
        return (f'{int(a):,}' if '.' not in a else a) + u
    v = int(a)
    if v >= 10**8:
        c, r = divmod(round(v / 10**4), 10**4)
        return f'約{c}億{r:,}万{u}'
    return (f'約{v / 10**4:.1f}'.replace('.0', '') + f'万{u}') if v >= 10**5 else f'{v:,}{u}'


MN = load('manual/mae.json')
FK = load('manual/fukame.json')['items']


def maru(s):
    """10万以上の人数や件数は、大きさがつかめるように丸める。"""
    def f(m):
        oku, man, rest, sen, tani = m.groups()
        n = int((oku or '0').replace(',', '')) * 10**8 + int(man.replace(',', '')) * 10**4 + int(rest.replace(',', '')) * (1000 if sen else 1)
        if n < 100000:
            return m.group(0)
        o, k = divmod(round(n / 10000), 10000)
        return '約' + (f'{o}億' if o else '') + (f'{k:,}万' if k else '') + tani
    return re.sub(r'(?:約)?(?:(\d+)億)?((?:\d,)?\d+)万((?:\d,)?\d+)(千)?(人|件|枚|基)', f, s)


def fukame(i):
    x = FK.get(i)
    if not x:
        return ''

    def li(l):
        a, b = l if isinstance(l, list) else (maru(l), l)
        return f'<li>{e(a)}</li>' if a == b else f'<li><span class="v1">{e(a)}</span><span class="v23">{e(b)}</span></li>'
    return f'<div class="kou"><h4>何に使われて、どのくらい?</h4><ul>{"".join(li(l) for l in x["lines"])}</ul>{"".join(src(u, t) for t, u in x["src"])}</div>'


def mae_li(x):
    """前の年と今の年の、会社と金額。"""
    return (f'<li><h4>{e(x["name"])}</h4><ul class="jb">' + ''.join(f'<li><span>{r["label"]}: {konm(r["co"])}</span><b>約{big(r["en"])}</b><small>{r["how"]}</small></li>' for r in x['rows'])
            + '</ul>' + (f'<p class="note">{e(x["note"])}</p>' if x['note'] else '') + '</li>')


def nagai_li(x):
    return (f'<li><h4>{e(x["name"])}</h4><p class="yen"><b>約{big(x["en"])}</b><span>何年かで払う全体の額</span></p><p>{konm(x["co"])}<br><small>{x["how"]}</small></p>'
            + (f'<p class="note">理由: {e(x["why"])}</p>' if x['why'] else '') + (f'<p class="note">{e(x["note"])}</p>' if x['note'] else '') + '</li>')


def mae(i):
    a = [mae_li(x) for x in MN['mae'] if i in x['id'].split('+')]
    b = [nagai_li(x) for x in MN['nagai'] if i == x['id']]
    return (f'<details class="tmpl"><summary>前の年は、どの会社だった?</summary><ul class="yl">{"".join(a)}</ul><p class="note">金額のちがいは、仕事の量や中身がちがうためもあります。</p></details>' if a else '') + (
        f'<details class="tmpl"><summary>何年かで払う、大きな契約</summary><ul class="yl">{"".join(b)}</ul></details>' if b else '')


def tenken(i):
    """国の点検で言われたことと、役所の答え。"""
    k = TK['items'].get(i)
    if not k:
        return ''
    return f'<div class="kou"><h4>国の点検で、言われたこと</h4><p><b>{k["who"]}</b><br>{e(k["easy"])}</p><p><b>役所の答え</b><br>{e(k["ans"] or "この質問への答えは、資料にのっていません。")}</p><p class="v3 note">元の文{"(一部)" if "……" in k["orig"] + k["orig_ans"] else ""}: {e(k["orig"])}{" 役所の答え: " + e(k["orig_ans"]) if k["orig_ans"] else ""}</p></div>'


def kouka(i):
    """その事業で、国が目印にしている数字の、目標と実績。"""
    k = KO['items'].get(i)
    if not k:
        return ''
    pv = f'<p>前の年度は{kazu(k["prev"])}でした。</p>' if k['prev'] else ''
    return f'<div class="kou"><h4>目標にとどいた?</h4><p>{e(k["easy"])}{"(少ないほど良い)" if k["less"] else ""}</p><p class="yen"><b>{kazu(k["now"])}</b><span>目標 {kazu(k["goal"])}</span></p><p class="ks{"" if k["ok"] else " one"}">{k["year"]}年度の目標に{"とどいた" if k["ok"] else "とどかなかった"}</p>{pv}<p class="v3 note">国の資料での名前: {e(k["orig"])}</p></div>'


# 2025年度の額だけを出すと、新しく始まったお金が見落とされる話。一覧や検索では、こちらの言い方を出す
ATARASHII = {'kyushoku': '2026年度の予算は約1,649億円', 'gasoline': '2026年度に約1.8兆円を追加', 'denki': '2026年度に約1.0兆円を追加'}


SOUDAN = {  # 話のページの上に出す一言。相談先(困っている人がすぐたどり着けるように)や、お金の決まり方
    'kyokasho': ('どの教科書を使うかは、公立の学校では、町や県の教育委員会が決めます。国と私立の学校は校長先生です。国は、えらばれた教科書を、作った会社から買います。', '文部科学省 教科書の決め方', 'https://www.mext.go.jp/a_menu/shotou/kyoukasho/gaiyou/04060901/1235087.htm', ('https://www.mext.go.jp/a_menu/shotou/kyoukasho/gaiyou/04060901/1235098.htm', '文部科学省 教科書の無償のしくみ')),
    'koukou': ('2026年4月から、家の収入に関係なく、授業料の支援を受けられるようになりました。対象は、日本国籍の人や永住者などです。支援の額には上限があります。申し込みがいるので、学校で聞いてください。', '参議院 高校の支援を変えた法律の説明', 'https://www.sangiin.go.jp/japanese/joho1/kousei/gian/221/meisai/m221080221008.htm'),
    'gasoline': ('国がガソリンの値段をおさえる目安は、1リットル170円でした。2026年10月に決めた方針では、12月に175円に上げ、春に向けて毎月5円ずつ上げていくのが基本です。値引きは少しずつ小さくなります。2026年度は、9月と10月に、予備費(急な出来事のために取っておくお金)から合わせて約1.8兆円を足すと決めました。', '財務大臣の記者会見(2026年10月30日)', 'https://www.mof.go.jp/public_relations/conference/my20261030.html', ('https://www.mof.go.jp/policy/budget/budger_workflow/budget/fy2026/r81030kakugikettei.pdf', '財務省 10月の予備費の決定'), ('https://www.mof.go.jp/policy/budget/budger_workflow/budget/fy2026/r80901kakugikettei.pdf', '財務省 9月の予備費の決定')),
    'denki': ('2026年12月から2027年2月の電気とガスの料金は、国が値引きします。標準的な家庭で、3か月で合わせて7,000円ほど安くなる見込みです。電気は1kWh(使った電気の量の単位)あたり、12月が1円、1月と2月が4.5円の値引きです。3月より後は、気候や燃料の値段を見て考えます。2026年度は、夏(7〜9月)の値引きに約5,135億円、この冬の値引きに約5,219億円を、予備費(急な出来事のために取っておくお金)から出すと決めました。', '首相官邸 支援の発表(2026年10月29日)', 'https://www.kantei.go.jp/jp/105/statement/2026/1029kaiken.html', ('https://www.mof.go.jp/policy/budget/budger_workflow/budget/fy2026/r81113kakugikettei.pdf', '財務省 11月の予備費の決定'), ('https://www.mof.go.jp/policy/budget/budger_workflow/budget/fy2026/r80526kakugikettei.pdf', '財務省 5月の予備費の決定')),
    'ijime': ('いじめや学校のことでつらいときは、電話「0120-0-78310」(24時間子供SOSダイヤル、無料)に相談できます。', '文部科学省 子供のSOSの相談窓口', 'https://www.mext.go.jp/a_menu/shotou/seitoshidou/06112210.htm'),
    'hatarakikata': ('働きすぎや、残業代が出ないなどで困ったら、「労働条件相談ほっとライン」0120-811-610(無料)。平日は夕方5時から夜10時、土日と祝日は朝9時から夜9時です(12月29日から1月3日は休み)。', '厚生労働省の相談窓口', 'https://www.check-roudou.mhlw.go.jp/lp/hotline/'),
    'douro': ('日本の道の8割は、市や町や村の道です。穴がある、暗いなどで困ったら、市役所や町役場へ。大きな道の穴や落ちた物は、電話「#9910」(無料、24時間)でも伝えられます。', '国土交通省 道路緊急ダイヤル', 'https://www.mlit.go.jp/road/dia/', ('https://www.mlit.go.jp/road/soudan/soudan_10b_01.html', '国土交通省 道路の長さ')),
    'kodoku': ('つらいときは、相談できます。電話やSNSの窓口があります。', '厚生労働省「まもろうよ こころ」', 'https://www.mhlw.go.jp/mamorouyokokoro/'),
    'konkyu': ('お金、仕事、住まいで困ったら、住んでいる市や町の相談窓口へ。', '厚生労働省の、相談窓口の案内', 'https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000059425.html'),
    'nanbyou': ('難病のことは、都道府県などの「難病相談支援センター」で相談できます。', '難病情報センターの一覧', 'https://www.nanbyou.or.jp/entry/1361'),
    'higaisha': ('犯罪の被害にあって困ったら、「法テラス」に相談できます。', '法テラスの、被害にあった方への案内', 'https://www.houterasu.or.jp/site/higaishashien/'),
    'hitorioya': ('ひとり親の困りごとは、住んでいる市や町の窓口で相談できます。', 'こども家庭庁の、ひとり親家庭のページ', 'https://www.cfa.go.jp/policies/hitori-oya'),
    'kaigo': ('介護で困ったら、住んでいる町の「地域包括支援センター」へ。', '厚生労働省の説明', 'https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/kaigo_koureisha/chiiki-houkatsu/'),
}


def soudan(tid):
    if tid not in SOUDAN:
        return ''
    t, label, u, *more = SOUDAN[tid]
    return f'<div class="story"><p>{e(t)}</p>{src(u, label)}{"".join(src(*m) for m in more)}</div>'


def seika():
    """使い道の話ごとに、世の中の数字・当事者の声・国の目標・お金の動きを並べる「よくなった?」のページ。"""
    with open(f'{OUT}/data/rs/projects.json', encoding='utf-8') as f:
        P = {x[0]: x for x in json.load(f)['rows']}
    S = SE['series']
    short = lambda tq: tq.rstrip('?？')
    theme = {}
    for ak, an, q, sid, sn, ts, t in topics():
        tid, tq, tx, ps = t
        m = SE['topics'][tid]
        ss, vs = [S[k] for k in m.get('s', [])], [SE['surveys'][k] for k in m.get('v', [])]
        g = ''
        for x in ss:
            zu = sgraph(x) or bars([(yl(x, y), v, fv(v, x['unit'])) for y, v in x['points']])
            note = f'<p class="note">{e(x["note"])}</p>' if x.get('note') and not x.get('warn') else ''
            g += f'<section class="zi"><h3>{e(x["name"])}</h3><p class="kt">{e(bun(x))}</p>{zu}{table(x)}{note}{src(x["src"][1], x["src"][0])}</section>'
        if not ss:
            g = '<p>このテーマの成果がわかる、長く続く公の数字は、まだ見つけられていません。</p>'
        v = ''
        for k, x in zip(m.get('v', []), vs):
            rows = [(a, b, fv(b, x['unit'])) for a, b in x['rows']]
            v += f'<section class="zi"><h3>{e(x["title"])}</h3><p class="who">{"" if k == "jieitai" else "答えた人: "}{e(x["who"])}</p>{bars(rows)}' + (f'<p class="note">{e(x["note"])}</p>' if x.get('note') else '') + f'{src(x["src"][1], x["src"][0])}</section>'
        if not v:
            v = '<p>このテーマに合う、当事者のアンケートは、まだ載せられていません。</p>'
        ko = ''.join(f'<section class="zi"><h3>{e(n)}</h3>{kouka(i)}</section>' for i, n in ps if i in KO['items'])
        ko = f'<div class="zis">{ko}</div><p class="note">目標は、国の役所が自分で決めたものです。</p>{src("https://rssystem.go.jp/", "国の事業の公開サイト")}' if ko else '<p>このテーマでは、国が結果を数字で出した目標を、まだ載せていません。</p>'
        hist = {}
        for i, _ in ps:
            for y, val in KE['money'][i]['hist'].items():
                hist[y] = hist.get(y, 0) + val
        h5 = [(f'{y}年度', val, big(val)) for y, val in sorted(hist.items())]
        okane_ = f'{bars(h5, hi="2025年度")}<p class="note">{"上の話にある事業の合計です。" if len(ps) > 1 else ""}事業が途中で始まったり、まとめ直されたりすると、前の年は少なく見えます。</p>' if len(h5) > 1 else f'<p>2025年度に約{big(sum(P[i][3] for i, _ in ps))}です。前の年とくらべられる記録はありません。</p>'
        body = f"""<p class="bk"><a href="{{r}}zei/{tid}.html">{e(tq)}</a></p><h1>お金をかけて、よくなった?</h1>
<p class="lead">「{e(short(tq))}」に関係する、世の中の数字と声を集めました。</p>
<p class="note">数字は世の中全体のものです。景気や人口など、ほかの理由でも変わります。このお金だけの成果とは言えません。</p>
<h2>世の中の数字は、どう変わった?</h2>{f'<p>{e(m["note"])}</p>' if m.get('note') else ''}{f'<div class="zis">{g}</div>' if ss else g}
<h2>{'いまの人数は?' if m.get('v') == ['jieitai'] else 'くらしている人は、どう答えた?'}</h2>{f'<div class="zis">{v}</div>' if vs else v}
<h2>国が決めた目標に、とどいた?</h2>{ko}
<h2>国が出したお金は?</h2>{okane_}
<p class="go"><a class="btn main" href="{{r}}zei/{tid}.html">お金の使い道を見る</a><a class="btn" href="index.html">ほかのテーマの成果</a><a class="btn" href="{{r}}kaiji.html#kuni">調べた結果を見せてもらう</a></p>"""
        page(f'seika/{tid}.html', f'よくなった? {tq}', f'「{short(tq)}」に関係する数字のグラフ、アンケート、国の目標と結果です。', body)
        theme.setdefault((ak, an), []).append((tid, tq, ss, vs))
    li = lambda tid, tq, small: f'<li><a href="{tid}.html"><span>{e(tq)}<small>{e(small)}</small></span></a></li>'
    body = f"""<h1>お金をかけて、よくなった?</h1>
<p class="lead">税金の使い道ごとに、世の中の数字の変化、アンケート、国の目標と結果を集めました。</p>
<p class="note">数字は世の中全体のものです。ほかの理由でも変わるので、お金だけの成果とは言えません。数字が見つかっていないテーマもあります。</p>
<p class="chips">{''.join(f'<a href="#{ak}">{an}</a>' for ak, an in theme)}</p>"""
    for (ak, an), L in theme.items():
        ari = [li(tid, tq, f'{ss[0]["name"]}: {yl(ss[0], ss[0]["points"][-1][0])} {fv(ss[0]["points"][-1][1], ss[0]["unit"])}' if ss else vs[0]['title']) for tid, tq, ss, vs in L if ss or vs]
        nai = [li(tid, tq, '国の目標とお金の動き') for tid, tq, ss, vs in L if not (ss or vs)]
        body += f'<section class="wp" id="{ak}"><h2>{an}</h2><ul>{"".join(ari)}</ul>' + (f'<details class="tmpl"><summary>数字がまだ見つかっていないテーマ({len(nai)})</summary><ul>{"".join(nai)}</ul></details>' if nai else '') + '</section>'
    page('seika/index.html', 'お金をかけて、よくなった?', '税金の使い道ごとに、成果がわかる数字のグラフやアンケートを集めました。', body)


def yokunatta(tid, ps):
    """使い道のページの上に出す、「よくなった?」への入口。"""
    k = SE['topics'][tid].get('s')
    if k:
        x = SE['series'][k[0]]
        t = f'<p><b>{e(x["name"])}</b><br>{e(bun(x))}</p>'
    elif SE['topics'][tid].get('v'):
        t = f'<p>{e(SE["surveys"][SE["topics"][tid]["v"][0]]["title"])}</p>'
    elif any(i in KO['items'] for i, _ in ps):
        t = '<p>国が決めた目標と結果、お金の動きをまとめました。</p>'
    else:
        t = '<p>成果がわかる公の数字は、まだ見つかっていません。お金の動きをまとめました。</p>'
    return f'<section class="yk"><h2>お金をかけて、よくなった?</h2>{t}<p class="go"><a class="btn" href="{{r}}seika/{tid}.html">{"グラフで確かめる" if k else "くわしく見る"}</a></p></section>'


def zei():
    """税金の使い道を、質問に答えながらしぼっていくページと、トピックごとのページ。"""
    with open(f'{OUT}/data/rs/projects.json', encoding='utf-8') as f:
        P = {x[0]: x for x in json.load(f)['rows']}
    pop, KT = KA['pop'], KE['topics']
    tot = lambda t: sum(P[i][3] for i, _ in t[3])
    BYID = {t[0]: t for *_, t in topics()}
    btn = lambda h, a, b='': f'<li><a href="{h}"><span>{a}{f"<small>{b}</small>" if b else ""}</span></a></li>'
    n = sum(1 for _ in topics())
    st = f'<section class="wp zs" id="hajime"><h2>どれがいちばん気になる?</h2><ul>' + ''.join(btn('#' + ak, an, '、'.join(s for s, _ in ss)) for ak, an, _, ss in TREE) + '</ul></section>'
    for ak, an, q, ss in TREE:
        st += f'<section class="wp zs" id="{ak}"><p class="bk"><a href="#hajime">最初の質問にもどる</a></p><h2>{q}</h2><ul>' + ''.join(btn(f'#{ak}-{i}', s, f'{len(ts)}つの話') for i, (s, ts) in enumerate(ss)) + '</ul></section>'
        for i, (s, ts) in enumerate(ss):
            st += f'<section class="wp zs" id="{ak}-{i}"><p class="bk"><a href="#{ak}">1つ前の質問にもどる</a></p><h2>{s}: 知りたいのは、どれ?</h2><ul>' + ''.join(btn(t[0] + '.html', t[1], ATARASHII.get(t[0]) or f'約{big(tot(t))}') for t in ts + [BYID[x] for x in ALSO.get(f'{ak}-{i}', [])]) + '</ul></section>'
    page('zei/index.html', '税金の使い道をさがす', f'質問に2つ答えると、気になる税金の使い道が見つかります。{n}の話があります。', f"""<h1>税金の使い道をさがす</h1>
{lv(f'質問に2つ答えると、あなたが気になりそうな使い道が出てきます。全部で{n}の話があります。', f'国の事業5,826件から{n}の話を選びました。金額は2025年度に実際に使った額です。', cls='lead')}
<div id="zq">{st}</div><p class="go"><a class="btn" id="omakase" href="{{r}}zei/kyushoku.html">おまかせで1つ見る</a><a class="btn" href="{{r}}kuni.html">言葉でさがす</a><a class="btn" href="{{r}}seika/index.html">よくなったか、数字で見る</a><a class="btn" href="{{r}}keiyaku.html">仕事を取った会社を見る</a></p>""")

    YK = {'k': '何年か分のお金をためて、少しずつ配る所', 'm': '補助金などを配る窓口。ここから会社や人に渡ります'}

    def one(i, name):
        x = P[i]
        m, k = KE['money'][i], KT.get(i)
        def uni(a):  # 書き方だけ違う同じ組を合わせる
            d = {}
            for n, y, k in a:
                y0 = d.get(konm(n), (0, ''))
                d[konm(n)] = (y0[0] + y, y0[1] or YK.get(k) or YAKU.get((i, konm(n)), ''))
            return d.items()
        hoka = lambda a: re.sub(r'ほか$', 'など、いくつかの合計', a)
        hs, cov = uni(m['to']), sum(t[1] for t in m['to']) / x[3]
        w = ''
        if k:
            w = '<h4>会社に頼んだ仕事は、どう決まった?</h4><ul class="jb">' + ''.join(f'<li><span>{konm(a)}</span><b>{big(y)}</b><small>{OUBO.get((i, konm(a)), "") or kisoi(h, m, r)}<span class="v23">。仕事の名前: {e(wt[:70])}</span></small></li>' for a, wt, y, h, m, r in k['top']) + '</ul>'
        fd = m['fund']
        kk = '<p class="ks one">このお金の多くは、何年かかけて使うためにためたもの(基金)です。1年で全部を使ったわけではありません。' + (f'{"2025年度の終わり" if fd[1] else "記録の時点"}に、{big(fd[2])}が残っていました。' if fd[2] else '') + '</p>' if fd else ''
        h5 = [(f'{y}年度', v, big(v)) for y, v in m['hist'].items()]
        now = m['now']
        yo = ''
        if now:
            yo = f'<p>2026年度は、はじめの予算が{big(now[0]) if now[0] else "0円"}' + (f'、前の年から残した分が{big(now[1])}' if now[1] else '') + 'です。年の途中で足すこともあります。</p>'
        hi = ('<h4>年ごとに、国が出したお金</h4>' + bars(h5, hi='2025年度') if len(h5) > 1 else '') + yo
        nx = '<h4>そこから、次に渡った先</h4><ul class="jb">' + ''.join(f'<li><span>{hoka(a)}</span><b>{big(y)}</b>{f"<small>{k}</small>" if k else ""}</li>' for a, (y, k) in uni(m['next'])) + '</ul>' if m['next'] else ''
        mo = f'<p class="note">ここにある先は、全体の約{max(1, round(cov * 100))}%です。ほかは、もっと小さい金額の所や、名前がのっていない所です。</p>' if hs and cov < .6 else ''
        saki = '<h4>国が、おもに渡した先</h4><ul class="jb">' + ''.join(f'<li><span>{hoka(a)}</span><b>{big(y)}</b>{f"<small>{k}</small>" if k else ""}</li>' for a, (y, k) in hs) + '</ul>' + mo if hs else ''
        top = f'<section class="zi"><h3>{e(name)}</h3><p class="yen"><b>約{big(x[3])}</b><span>1人あたり約{x[3] / pop:,.{0 if x[3] / pop >= 10 else 1}f}円</span></p>{kk}'
        ue = f'<details class="tmpl"><summary>国が直接渡した先を見る(全体の約{max(1, round(cov * 100))}%)</summary>{saki}</details>' if hs and cov < .1 else saki
        ue += ('<p class="note">渡した先の額が、国が出した額より多くなっています。入場料など、自分でかせいだお金も入っているためと見られます。</p>' if cov > 1.01 else '') + nx + w
        end = f'<p class="v23 note">国の事業の名前: {e(x[1].strip())}({e(x[2])}、番号{i})</p></section>'
        naka = fukame(i)
        if naka:
            return f'{top}{naka}{hi}{ue}{kouka(i)}{mae(i)}{tenken(i)}{end}'
        # 何に使ったかの説明がまだない話は、目標を先に出し、渡した先と契約はたたむ(くわしい表示では開く)
        ue += mae(i)
        fold = f'<details class="tmpl" data-open2><summary>だれに渡して、どう決まった?(会社や団体の名前)</summary>{ue}</details>' if ue else ''
        return f'{top}{kouka(i)}{hi}{fold}{tenken(i)}{end}'
    for ak, an, q, sid, sn, ts, t in topics():
        tid, tq, tx, ps = t
        oth = [u for u in ts if u[0] != tid]
        y = tot(t)
        hd = f'<p class="yen dai"><b>約{big(y)}</b><span>2025年度に国が出したお金</span><span>1人あたり約{y / pop:,.{0 if y / pop >= 10 else 1}f}円</span></p>'
        zis = ''.join(one(*p) for p in ps)
        ko = '1社だけ' in zis
        if tid == 'kyushoku':  # 2025年度の額だけを大きく出すと、新しいお金が見落とされる
            hd = f'<p class="yen dai"><b>約1,649億円</b><span>2026年度の予算(公立の小学校の給食費の分)</span></p><p class="note">下の中身は、2025年度に使った約{big(y)}の分です。</p>'
        body = f"""<p class="bk"><a href="index.html#{sid}">{an}: {sn}</a></p><h1>{e(tq)}</h1>{hd}<p class="lead">{e(tx)}</p>{soudan(tid)}
{yokunatta(tid, ps)}
{'<p class="go"><a class="btn" href="{r}keiyaku.html#ai">だれが受け取ったかを、くわしく見る</a></p>' if tid == 'gakkouai' else '<p class="go"><a class="btn" href="{r}keiyaku.html#koukoku">広告の会社が、どうえらばれたかを見る</a></p>' if tid == 'oshirase' else ''}
<h2>{'中身' if len(ps) > 1 else 'もう少しくわしく'}</h2><div class="zis">{zis}</div>
<p class="note">国の役所の中で移しただけのお金は、のせていません。「次に渡った先」は同じお金がもう一度通る所なので、足し算しないでください。{'「手をあげたのは1社だけ」でも、悪いこととは限りません。' if ko else ''}{'目標の数字は、国が目印にしているものです。ほかの理由でも変わるので、このお金だけの成果とは言えません。' if any(i in KO['items'] for i, _ in ps) else ''}{'点検で言われたことは、一部を短く書きかえたものです。専門家1人の意見のこともあります。' if any(i in TK['items'] for i, _ in ps) else ''}{src('https://rssystem.go.jp/', '国の事業の公開サイト')}</p>
<section class="wp"><h2>次は、どれを見る?</h2><ul>{''.join(btn(u[0] + '.html', u[1]) for u in oth[:4])}{btn('index.html', 'ちがうことを聞く')}</ul></section>
<p class="go"><a class="btn" href="{{r}}onegai.html">「こうしてほしい」を議会に出す</a><a class="btn" href="{{r}}kaiji.html#kuni">もっとくわしい資料を見せてもらう</a></p>"""
        page(f'zei/{tid}.html', tq, f'{tx[:60]} 2025年度に国が出したのは約{big(y)}。', body)


def keiyaku():
    S0 = KE['stat']
    pct = lambda a, b: round(a / b * 100)
    U = [('hito', '働く人'), ('itaku', 'よその会社など'), ('koukoku', '広告を出す'), ('hoka', '物や会場など'), ('kanri', '会社の運営'), ('zei', '消費税')]

    def uchi(v):
        u = v.get('uchi')
        if not u or set(u) <= {'hoka'}:
            return ''
        t = sum(u.values())
        xs = [(k, n, u[k]) for k, n in U if u.get(k)]
        return f'<div class="seg u" role="img" aria-label="{"、".join(f"{n}{pct(y, t)}%" for _, n, y in xs)}">' + ''.join(f'<i class="{k}" style="flex:{y}"></i>' for k, _, y in xs) + '</div><p class="cn u">' + ''.join(f'<span class="{k}">{n} {big(y)}</span>' for k, n, y in xs) + '</p>'

    def tag(v):
        return f'<p class="ks{" one" if v["n"] == 1 and v["h"] in "nskb" else ""}">{kisoi1(v)}</p>'

    def moto(v):
        return f'<p class="v3 note">{e(v["who"])}「{e(v["what"])}」({e(v["how"])})</p>'
    ai = []
    for v in KE['ai']:
        d = next((t for n, y, t in AIJOBS if n in v['name'] and abs(v['y'] - y * 10**4) < 10**4), None)
        if d:
            to = [f'{konm(a)}({big(y)})' for a, y in v.get('to') or [] if a != 'その他']
            ai.append(f'<li><h3>{konm(v["name"])}</h3><p class="yen"><b>{big(v["y"])}</b></p><p>{e(d)}</p>{tag(v)}{uchi(v)}{f"""<p>次に頼んだ相手: {"、".join(to[:6])}{"など" if len(to) > 6 else ""}</p>""" if to else ""}{moto(v)}</li>')
    assert len(ai) == len(AIJOBS), len(ai)
    ad = {}
    for co, i, w, t, x in ADJOBS:
        j = [v for v in KE['ad'] if v['co'] == co and v['id'] in i.split('+') and w in v['what']]
        assert len(j) == len(i.split('+')), (co, i, w, len(j))
        y = sum(v['y'] for v in j)
        v = j[0]
        to = list(dict.fromkeys(konm(a) for a, _ in v.get('to') or [] if a != 'その他'))
        ad.setdefault(co, []).append((y, f'<li><h4>{e(t)}</h4><p class="yen"><b>約{big(y)}</b></p>{f"""<p class="ks">{OUBO[(v["id"], konm(v["co"]))]}</p>""" if (v["id"], konm(v["co"])) in OUBO else tag(v)}{f"<p>{e(x)}</p>" if x else ""}{uchi(v) if len(j) == 1 else ""}{f"""<p>次に頼んだ会社: {"、".join(to[:5])}{"など" if len(to) > 5 else ""}</p>""" if to else ""}{moto(v)}</li>'))
    ads = ''.join(f'<section class="adk" id="ad{n}"><h3>{e(co)}</h3><ul class="yl">{"".join(h for _, h in sorted(a, key=lambda t: -t[0]))}</ul></section>' for n, (co, a) in enumerate(ad.items()))
    cons = ''.join(f'<li><span>{e(c["name"])}</span><b>約{big(c["y"])}</b><small>{c["n"]}件。会社の数が分かる{c["r_n"]}件のうち、手をあげたのが1社だけは{c["r_one"]}件({pct(c["r_one"], c["r_n"])}%)</small></li>' for c in KE['cons'])
    a = S0['all']
    # 大きい1社だけの例。記録が変わって条件に合わなくなったら、文を直すために止める
    (ay, ar, aw), = KE['acn']
    acn = next(c['y'] for c in KE['cons'] if c['name'] == 'アクセンチュア')
    assert not aw and .45 < ay / acn < .6, (ay, acn, aw)
    MOD = 'https://www.mod.go.jp/j/budget/chotatsu/naikyoku/nyuusatu/2024/1219e.pdf'
    DG = 'https://www.digital.go.jp/'
    body = f"""<h1>その仕事、どの会社がどう取った?</h1>
<p class="lead">国は、調べもの、広告、機械づくりなどを会社に頼みます。どの会社を、どうやってえらんだのか。お金は何に使われたのか。国の記録から取り出しました。</p>
<p class="chips"><a href="#ai">学校のAI 815億円</a><a href="#gennai">国の職員のAI</a><a href="#koukoku">広告の会社</a><a href="#kaigi">調べものの会社</a><a href="#mae">前の年と比べる</a><a href="#nagai">何年かの契約</a><a href="#mikata">高すぎないか、確かめるには</a><a href="#sagasu">会社の名前でさがす</a></p>
<section><h2>くらべたのに、1社しか来ない</h2><p class="yen dai"><b>{pct(a['one'], a['n'])}%</b><span>会社をくらべてえらぶはずの仕事{a['n']:,}件のうち、手をあげたのが1社だけだった割合(2025年度)</span></p>
<h3>手をあげた会社が多いほど、値段は下がっている</h3>{bars([(f'{q}社{"以上" if q == 4 else ""}', m, f'{m:.0f}%') for q, _, m, _ in KE['kazu']], hi='1社')}
<p class="note">国が決めた上限の値段を100%としたとき、いくらで決まったか。仕事を値段の順にならべた、まんなかの仕事の数字です。1社だけの仕事では、{KE['kazu'][0][3]}%が上限ぎりぎり(99%以上)で決まりました。仕事の種類が違うので、会社の数だけが理由とは言えません。</p>
<p>1社だけだと、値段や中身をくらべられません。ただし、その会社にしかできない仕事や、期間が短くて人が集まらない仕事もあります。<b>1社だけ、というだけで悪い仕事とは言えません。</b></p>{src(KE['source'], '国の事業の公開サイト')}
<div class="story"><h3>えらび方は、おもに4つ</h3><ul><li><b>値段でくらべる</b>: いちばん安い会社に頼みます。</li><li><b>値段と中身でくらべる</b>: 安さと、計画の良さを点数にします。</li><li><b>案の良さでくらべる</b>: 計画を出してもらい、いちばん良い会社と値段を話し合います。</li><li><b>くらべずに決める</b>: その会社にしかできない、急いでいる、などのときです。入札をしても決まらず、話し合いで決めることもあります。</li></ul>
<p>値段でくらべるときは、国が先に「これより高いと頼まない」という上限を決めます。上限の100%に近いほど、国の見こみどおりの値段で決まったということです。</p></div></section>
<section id="ai"><h2>学校のAIに815億円。だれが受け取る?</h2>
<p class="lead">815億円のほとんどは、<b>まだ受け取る会社が決まっていません。</b>2027年度の予算の案で、これから国会で話し合います。</p>
<ul class="yl"><li><h3>先生や子どもがAIを安全に使うための、ネットの設備</h3><p class="yen"><b>746億円</b><span>全体の約9割</span></p><p>子どもの成績などがもれないように、データを守るしくみを入れます。インターネットの先にある大きなコンピューターを借りて使います。</p></li>
<li><h3>そのほか</h3><p class="yen"><b>約69億円</b></p><ul class="jb"><li><span>教科書などを、AIで使いやすいデータにする</span><b>59億円</b></li><li><span>学校用のAIアプリを試す</span><b>7億円</b></li><li><span>先生の研修、あぶない点を調べる</span><b>3億円</b></li></ul></li></ul>
{src('https://www.kyobun.co.jp/article/2026122502', '教育新聞')}{src('https://www.mext.go.jp/content/20261215-ope_dev02-000051778_1.pdf', '文部科学省の予算の案(16ページ)')}{src('https://www.mext.go.jp/content/20260930-mxt_shuukyo01-000052309_7.pdf', '文部科学省の9月の資料(3ページ)')}
<div class="story"><h3>746億円の流れ</h3><ol><li><b>国</b>が、費用の一部(3分の1か、半分)を出します。</li><li><b>県や市町村</b>が、残りを出して、会社をえらびます。</li><li><b>会社</b>が、設備を入れます。</li></ol><p>つまり、会社をえらぶのは国ではなく、<b>あなたの町</b>です。国の9月の計算では、1つの学校で、先生用のシステムに680万円、データを守るしくみに1,000万円までを見こんでいます。町の契約がこれより高いか安いかは、くらべる目安になります。</p></div>
<h3>前の年の、にた仕事を見てみよう</h3><p>2025年度に、国が学校のAIの実験などで使ったのは約9億900万円です。1,600万円より大きい、おもな仕事{len(ai)}件をならべました。</p><p>先生の仕事に生成AIを使う学校は、2024年度の2.7%から、2025年度は17.2%に増えました。国の目標は50%でした。</p>
<ul class="yl">{''.join(ai[:3])}</ul><details class="tmpl"><summary>ほかの{len(ai) - 3}件を見る</summary><ul class="yl">{''.join(ai[3:])}</ul></details>
<p class="note">「働く人」は、その仕事をした人の給料などです。調べものや実験の仕事では、多くなるのがふつうです。1時間いくらで計算したか、何時間かかったかは、この記録では分かりません。{src(KE['source'], '国の事業の公開サイト')}</p></section>
<section id="gennai"><h2>国の職員が使うAIは、どうえらぶ?</h2><p class="lead">国の職員が使うAIのしくみに「源内(げんない)」があります。そこで使う日本のAIは、次のように決めています。</p>
<ol class="steps"><li><b>2026年3月</b>募集に15件の応募があり、7件をえらびました。書類と、その日にはじめて出す50問のテストなどで調べました。</li><li><b>2026年5月</b>2社がやめて、5社と契約しました(NTTデータ、ソフトバンク、日本電気、富士通、Preferred Networks)。2026年度はためすだけで、使用料は無料です。動かすためのお金は、デジタル庁が出します。</li><li><b>2026年12月28日から2027年1月27日</b>2027年度に、お金を払って使うAIを募集しています。</li></ol>
<p><b>聞くとしたら:</b> テストは何点だったのか。無料でためした会社が、次に有利にならないようにしているか。いくらまでで買うのか。</p>{src(DG + 'news/10d55c63-b3e1-42b9-9cc5-93a06943ae0e', 'デジタル庁の募集の結果')}{src(DG + 'assets/contents/node/information/field_ref_resources/207cadc2-c218-42f6-92ec-c0eda476b49c/0d5db10f/20260529_news_genai_outline_01.pdf', 'デジタル庁の契約した会社の一覧')}{src(DG + 'policies/genai/cf9e35b6-77e5-4379-ba20-adcdba5bbb5b', 'デジタル庁の2027年度の募集')}</section>
<section id="koukoku"><h2>広告の仕事は、どうやって決まった?</h2>
<p class="lead">電通にいちばん大きい金額を払った新聞などの広告は、5社の中から、値段と中身でえらばれました。一方で、くらべずに電通に頼んだ仕事もあります。</p>{ads}
<p class="note">2025年度の、おもな仕事です。広告の会社に払ったお金には、テレビ局や新聞社に払う広告の代金も入っています。会社のもうけがいくらかは、この記録では分かりません。{src(KE['source'], '国の事業の公開サイト')}</p></section>
<section id="mae"><h2>前の年は、どの会社だった?</h2><p class="lead">同じと見られる仕事を、前の年とならべました。このサイトがえらんだ一部です。</p>
<p class="note">金額のちがいは、仕事の量や中身がちがうためもあります。値上がりや値下がりとは言えません。会社が変わることも、変わらないことも、それだけで良い悪いは言えません。</p>
<details class="tmpl"><summary>{len(MN["mae"])}件を見る</summary><ul class="yl">{"".join(map(mae_li, MN["mae"]))}</ul></details>{src(KE["source"], "国の事業の公開サイト")}</section>
<section id="nagai"><h2>何年かで払う、大きな契約</h2><p class="lead">自衛隊の装備、大きな工事、役所のシステムには、何年かに分けて払う約束があります。</p>
<p class="note">金額は全体の額で、2025年度に払った額ではありません。一部をえらんだもので、全部ではありません。</p>
<details class="tmpl"><summary>{len(MN["nagai"])}件を見る</summary><ul class="yl">{"".join(map(nagai_li, MN["nagai"]))}</ul></details>{src(KE["source"], "国の事業の公開サイト")}</section>
<section id="kaigi"><h2>調べものや計画づくりを頼まれる会社</h2><p class="lead">「コンサル」と呼ばれる会社などです。国の仕事を、調べ、計画し、進める手伝いをします。国が直接頼んだ分をまとめました。</p><ul class="jb">{cons}</ul>
<p class="note">国の全体では、1社だけの割合は{pct(a['one'], a['n'])}%です。大きなコンピューターを作る仕事や、補助金を配る窓口の仕事も入っています。{src(KE['source'], '国の事業の公開サイト')}</p>
<div class="story"><h3>アクセンチュアの約{big(acn)}の半分は、1つの仕事</h3><p><b>約{big(ay)}</b>は、防衛省の1つの仕事です。防衛省と自衛隊のコンピューターのしくみが安全かを確かめる仕事を、手伝います。</p><p class="ks one">手をあげたのは1社だけ。上限の値段の{ar:.1f}%で決まりました</p><p>10億円以上で1社だけの仕事は、国の記録に理由を書く欄があります。この仕事は、そこが空いています。なぜ空いているかは、記録からは分かりません。会社に直接頼んだ仕事で、10億円以上で1社だけだったのは{KE['big1'][0]}件あり、そのうち{KE['big1'][1]}件が空いています。</p><p><b>聞くとしたら:</b> なぜ1社だけだったのか。何人が何時間働く計算なのか。</p>{src(KE['source'], '国の事業の公開サイト(防衛省・事業番号5886)')}{src(MOD, '防衛省の入札の公告')}</div></section>
<section id="tenken"><h2>国の点検でも、言われていること</h2><p>国は毎年、外の専門家や役所の中のチームに、お金の使い方を見てもらっています。お金の渡し方について言われたことを、4つえらびました。</p><div class="zis">{''.join(f'<section class="zi"><h3><a href="zei/{t}.html">{e(n)}</a></h3><p>{e(TK["items"][i]["easy"])}</p><p><b>役所の答え</b><br>{e(TK["items"][i]["ans"])}</p></section>' for i, t, n in (('3649', 'chusho', '小さな会社への補助金'), ('7153', 'daikibo', '大きな工場への補助金'), ('2091', 'gan', '国立がん研究センター'), ('5389', 'beigun', 'アメリカ軍の基地の引っこし')))}</div><p class="note">短く書きかえています。専門家1人の意見のこともあります。</p>{src('https://rssystem.go.jp/', '国の事業の公開サイト')}</section>
<section id="mikata"><h2>高すぎないか、自分で確かめるには</h2><ol><li><b>何社が手をあげた?</b> 1社だけなら、なぜほかの会社が来なかったのかを聞きます。</li><li><b>上限の何%だった?</b> 100%に近く、しかも1社だけなら、値段の決め方を聞きます。</li><li><b>よその会社に、どれだけ回した?</b> ほとんどを回しているなら、間の会社が何をしたのかを聞きます。</li><li><b>何が良くなった?</b> お金を使ったあと、何人が使い、どう変わったのかを聞きます。</li></ol>
<div class="story"><h3>働く人のお金は、どう計算する?</h3><p>文部科学省が仕事を会社に任せるときは、働く人のお金は「<b>1時間のお金 × 働いた時間</b>」で計算するのが基本です。働いた人が自分で毎日記録をつけ、終わったら国が記録を調べて、払う額を決めます。仕事を全部ほかの会社に任せることは禁止で、一部を任せるときは国の許可がいります。</p><p>だから「<b>1時間いくらで、何時間かかりましたか</b>」は、聞く意味のある質問です。</p><p class="note">文部科学省の標準の決まりです。ほかの省や、できあがった物にお金を払う仕事には、そのまま当てはまりません。</p>{src('https://www.mext.go.jp/content/20261016-mxt_kaikesou01-100003461_1.pdf', '文部科学省の委託の手引き')}</div>
<p>町の仕事は、市役所や町役場のサイトで「入札結果」とさがすと見られます。のっていなければ、だれでも資料を見せてもらうお願いができます。</p>
<p class="go"><a class="btn main" href="kaiji.html#kuni">資料を見せてもらう</a><a class="btn" href="onegai.html">議会に聞いてもらう</a></p></section>
<section id="sagasu"><h2>会社の名前でさがす</h2><p>国が2025年度に直接頼んだ、1億円以上の仕事{KL['count']:,}件からさがせます。</p>
<form class="find" id="cf"><label>会社の名前か、仕事の言葉<input id="cq" type="search" required placeholder="例: 電通"></label><label class="ck"><input type="checkbox" id="k1"> 1社だけの仕事</label><button class="btn main">さがす</button></form><p id="cs" role="status"></p><div id="cl"></div>
<p class="note">仕事の名前は、国の記録のままです。</p></section>
<section><h2>数字の見方</h2><ul><li>国の記録には、金額の大きい支払い先だけがのっています。全部の仕事ではありません。</li><li>会社の数が書かれていない仕事は、割合の計算に入れていません。</li><li>何年かにまたがる約束で払ったお金は、会社どうしの表、割合、検索に入っていません。大きなコンピューターや自衛隊の仕事に多く、国の記録では別の表になっています。</li><li>1つの仕事の金額が、その事業の1年分より大きいものは、書きまちがいの疑いがあるので外しました。</li><li>1社だけだった理由が国の記録にあるのは、おもに10億円以上の仕事です。</li><li>役所の書きまちがいがあるかもしれません。大事なことに使うときは、元の資料も見てください。</li></ul></section>"""
    page('keiyaku.html', 'その仕事、どの会社がどう取った?', '学校のAIに815億円。電通の広告。何社が競い、お金は何に使われたのか。国の契約の記録を、やさしい言葉で。', body)


def senkyo():
    ST = {1: '数字が出ている', 2: '始まった', 3: 'これから'}

    def law(x):
        n, d, about, s, now, u, more = x
        a = f'<a class="src" href="{e(u)}">どの会派が賛成したか</a>' if u.startswith('kokkai/') else src(u, '国会の記録')
        return (f'<li><h3>{e(n)}</h3><p>{e(about)}</p><details><summary>そのあと、どうなった?({ST[s]})</summary><p class="now s{s}"><b>{ST[s]}</b>{e(now)}</p><p class="note">{jd(d)}に国会で決まりました。 {a}{"".join(src(y, t) for t, y in more)}</p></details></li>')
    def laws(a):  # 長くならないように、4つめからはたたむ
        more = f'<details class="tmpl"><summary>ほかの{len(a) - 3}個を見る</summary><ul class="law">{"".join(map(law, a[3:]))}</ul></details>' if len(a) > 4 else ''
        return f'<ul class="law">{"".join(map(law, a[:3] if more else a))}</ul>{more}'
    tm = ''.join(f'<section id="{t["id"]}"><h3 class="tm">{t["name"]}<small>{jd(t["frm"])}から{jd(t["to"]) if t["to"] else "いま"}</small></h3>{laws(t["laws"])}</section>' for t in reversed(SK['terms']))
    n = [x[3] for t in SK['terms'] for x in t['laws']]
    body = f"""<h1>次の選挙と、変わったこと</h1>
<p class="lead">次の大きな選挙は、2027年4月11日(日)と25日(日)です。11日は41の道府県の議会など、25日は市や町などです。18歳から投票できます。</p>
<p>都道府県の議員は、県立の高校、警察、大きな道路などに、いくら使うかを決めます。{'、'.join(p['name'] for p in KP if p['next'] != '2027-04-11')}の議会は、別の日に選挙をします。</p>
<p class="until" id="until" data-d="2027-04-11" hidden></p>
<p class="go"><a class="btn main" href="senkyo.ics" download>投票日をカレンダーに入れる</a><a class="btn" href="tohyo.html">投票のしかた</a><a class="btn" href="tohyo.html#mayou">だれに入れるか、どう決める?</a></p>
<section><h2>これからの選挙</h2><ol class="tl">
<li><b>2027年4月11日</b><h3>都道府県と、大きな市</h3><p>41の道府県の議員をえらびます。8つの道府県では知事の選挙も、大きな市(指定都市)では市長や議員の選挙もあります。議員の選挙は、4月3日から10日まで、先に投票できます(知事は3月26日から)。<a href="tohyo.html">自分の県の投票日</a></p></li>
<li><b>2027年4月25日</b><h3>市、東京の区、町、村</h3><p>市長や町長、議員をえらびます。小中学校の給食、校則、ごみ、公園など、いちばん近くのことを決める人たちです。この日に選挙がない所もあります。{src(KEN['source']['law'], '投票日を決めた法律')}</p></li>
<li><b>2028年の夏ごろ</b><h3>参議院</h3><p>国会議員の選挙です。参議院の議員の半分をえらびます。</p></li>
<li><b>いつになるか分からない</b><h3>衆議院</h3><p>国会議員の選挙です。首相が「解散」を決めると、選挙になります。解散がなければ、いまの任期は2030年2月までです。</p></li></ol>
{src(KSRC['san'], '参議院の名簿')}{src(KSRC['shu26'], '総務省 前の衆議院選挙')}</section>
<section id="kawatta"><h2>前の選挙から、何が変わった?</h2>
<p>選挙でえらばれた人たちが、選挙と選挙の間に決めた法律です。{len(n)}個をえらびました。このうち、始まったあとの数字があるのは{n.count(1)}個です。</p>
<p class="note">前と後の数字を並べています。変わった理由が、その法律だけとは限りません。くらしに近いものを中心にえらんだので、全部ではありません。<a href="kokkai/saiketsu.html">ほかの法律も見る</a></p>
{tm}</section>
<section><h2>くらしの数字</h2><dl class="facts">{"".join(f'<div><dt>{a}</dt><dd><b>{b}</b><small>{c}</small>{src(u, t)}</dd></div>' for a, b, c, u, t in SK["kurashi"])}</dl></section>
<section class="ask"><h2>えらぶときに見られるもの</h2><p class="go"><a class="btn main" href="tohyo.html#mayou">だれに入れるか、どう決める?</a><a class="btn" href="ken/index.html">自分の県を見る</a><a class="btn" href="koyaku.html">政党の約束は守られた?</a><a class="btn" href="kokkai/index.html">地元の国会議員を見る</a></p></section>"""
    page('senkyo.html', '次の選挙と、変わったこと', '次の選挙はいつか。前の選挙から、どんな法律ができて、何が変わったか。', body, og='og-tohyo.png')


def koyaku():
    L = {1: 'できた', 2: '途中', 0: 'まだ', 3: '反対になった'}
    ids = {v['id'] for v in KK['votes']}

    VT = {v['id']: v.get('easy') or v['title'] for v in KK['votes']}

    def link(u, s=1):
        if not u:
            return ''
        if u.startswith('v:'):
            assert u[2:] in ids, u
            return f'<a class="src" href="kokkai/saiketsu.html#v{u[2:]}">{"どの会派が賛成したか" if s == 1 else f"関係する法律の賛否: {e(VT[u[2:]])}"}</a>'
        h = u.split('/')[2]
        return src(u, '国会の記録' if h.endswith(('sangiin.go.jp', 'shugiin.go.jp', 'kokkai.ndl.go.jp')) else '政府の資料' if h.endswith(('.go.jp', '.lg.jp')) else '役所の説明' if '.city.' in h else '記事')

    def item(i, ya):
        b = f'<p class="bill">この党も法案を出しました: {e(i["billnote"])}{src(i["bill"], "国会の記録")}</p>' if i['bill'] else ''
        return f'<li class="s{i["s"]}"><h4><em>{L[i["s"]]}</em>{e(i["easy"])}</h4><p>{e(i["now"])}{f"""<span class="when"> {jd(i["date"])}</span>""" if i["date"] else ""}</p>{b}<p class="note"><span class="v23">公約集の言葉: 「{e(i["orig"])}」 </span>{link(i["src"], i["s"]) if i["src"] and i["src"] != i["bill"] else ""}{src(i["page"], "党の政策のページ") if i.get("page") else ""}{src(*i["more"]) if i.get("more") else ""}</p></li>'

    def small(pid):
        g = {'kyosan': '日本共産党', 'inochi': 'いのちの党', 'hoshu': '日本保守党', 'mirai': 'チームみらい'}.get(pid)
        if not g:
            return False
        c = Counter(m['house'] for m in KK['members'] if m['group'].startswith(g))
        return c['衆議院'] < 20 and c['参議院'] < 10

    def kurabe():
        out = ''
        for name, keys, *now in KY['kurabe']:
            rows, none = '', []
            for p in P:
                hit = [i for i in p['items'] if any(k in i['orig'] for k in keys)]
                if not hit:
                    none.append(p['name'].split('(')[0])
                rows += ''.join(f'<li class="s{i["s"]}"><h4><em>{L[i["s"]]}</em><a href="#{p["id"]}">{e(p["name"].split("(")[0])}</a></h4><p>{e(i["easy"])}</p></li>' for i in hit)
            out += f'<details><summary>{e(name)}({len(P) - len(none)}党)</summary>{f'<p><b>いま決まっていること:</b> {e(now[0])}</p>' if now else ''}<ul class="pl">{rows}</ul>' + (f'<p class="note">ここで調べた約束の中にない党: {e("、".join(none))}</p>' if none else '') + '</details>'
        return f'<section id="kurabe"><h2>同じ話で、党をくらべる</h2><p>気になる話を開いてください。ここにあるのは、調べた約束だけです。ない党が、その話に何も言っていないとは限りません。</p>{out}</section>'

    def party(p):
        it, n = p['items'], len(p['items'])
        c = {k: sum(i['s'] == k for i in it) for k in L}
        ya = p['side'] == '野党'
        bl = sum(bool(i['bill']) for i in it)
        bar = ''.join(f'<i class="s{k}" style="flex:{c[k]}"></i>' for k in (1, 2, 0, 3) if c[k])
        return f"""<article class="pt" id="{p['id']}"><h3>{e(p['name'])}</h3><p class="yen"><b>{n}個のうち{c[1]}個できた</b><span>達成率{round(c[1] / n * 100)}%</span></p>
<div class="seg" role="img" aria-label="できた{c[1]}、途中{c[2]}、まだ{c[0]}、反対になった{c[3]}">{bar}</div><p class="cn"><span class="s1">できた {c[1]}</span><span class="s2">途中 {c[2]}</span><span class="s0">まだ {c[0]}</span>{f'<span class="s3">反対になった {c[3]}</span>' if c[3] else ''}</p>
{f'<p>自分たちも法案を出した約束: <b>{n}個のうち{bl}個</b></p>' if ya else ''}
{'<p class="note">この党は議員の数が少なく、1党だけでは法律の案を出せません(衆議院は20人、参議院は10人が必要です)。ほかの党と一緒なら出せます。</p>' if small(p['id']) else ''}
<details><summary>約束を1つずつ見る</summary><p class="note">資料の名前がない「まだ」の約束は、<a href="kokkai/saiketsu.html">2026年に決まった法律の一覧</a>にありませんでした({jd(KY["checked"])}に確認)。</p><ul class="pl">{''.join(item(i, ya) for k in (1, 2, 0, 3) for i in it if i['s'] == k)}</ul>{src(p['src'], p['srcname'])}</details></article>"""
    P = KY['parties']
    body = f"""<h1>選挙の約束は、守られた?</h1>
<p class="lead">2026年2月の衆議院選挙で、9つの党が出した約束(公約)が、いまどうなったかを調べました。国の選挙の約束です。2027年4月の県や市の選挙とは別です。{jd(KY['checked'])}の時点です。</p>
<div class="story"><h2>見る前に知っておくこと</h2><ul><li><b>できた</b>は、約束したことが決まったものです。<b>途中</b>は、一部だけ決まったものや、進んでいるものです。<b>反対になった</b>は、約束と逆のことが決まったものです。その党が決めたとは限りません。達成率には「できた」だけを数えます。</li>
<li><b>野党の数字は、低くなるのがふつうです。</b>法律を決めるには、国会で半分より多い賛成が要るからです。だから、法律の案を出したかどうかも並べました。</li>
<li>自分の考えと合う約束か、賛成できない約束かは、人によって違います。数字が高い党が良い党、という意味ではありません。</li></ul><details><summary>数え方を、くわしく</summary><ul><li>約束の言葉どおりに数えています。「案を出す」という約束は、出したら「できた」です。「決める」「変える」という約束は、決まるまで「まだ」です。「考える」「進める」という約束は、めざす中身が決まったかで見ます。</li><li>選挙から、まだ1年もたっていません。衆議院の任期は、長くて4年です。</li><li>議員が少ないと、案も出せません。衆議院は20人、参議院は10人の仲間が要ります。お金のかかる案なら、もっと多くの人数が要ります。</li></ul></details></div>
{kurabe()}
<section><h2>与党(いまの政府を作っている党)</h2><div class="pts">{''.join(party(p) for p in P if p['side'] == '与党')}</div></section>
<section><h2>野党(ほかの党)</h2><div class="pts">{''.join(party(p) for p in P if p['side'] == '野党')}</div></section>
<section><h2>調べ方</h2><ul><li>それぞれの党の公約集の、大きな見出しから、できたかどうかを確かめられる約束をえらびました。全部の約束ではありません。</li><li>「がんばる」「強くする」など、確かめられない言葉は入れていません。選挙の前に決まっていたことも入れていません。</li><li>約束の数は党によって違うので、率だけでくらべないでください。</li><li>並び順は、与党、野党の順です。野党は、この選挙で衆議院に当選した人が多い順です。</li><li>社民党、減税日本・ゆうこく連合など、ほかの党はまだ調べていません。</li></ul>
<p class="go"><a class="btn" href="about.html#fix">まちがいを知らせる・反論する</a><a class="btn" href="kokkai/saiketsu.html">法律の賛成・反対を見る</a></p></section>"""
    page('koyaku.html', '選挙の約束は、守られた?', '2026年の衆議院選挙で9つの党が出した約束は、いまどうなったか。できた、途中、まだに分けて、やさしい言葉で。', body)


KOKKAI = '<section><h2>国会</h2><p id="s2" role="status">言葉を入れてください。</p><div id="l2"></div><p class="note">国会の結果は、国立国会図書館の「国会会議録検索システム」からその場で取り寄せます。入れた言葉は同館へ送られます。</p></section>'


def sagasu():
    ns = {p['slug']: p['name'] for p in KP if p['slug'] in GIKAIS and (p['slug'] == 'fukuoka' or GK[p['slug']]['questions'])}
    dd = {s: [d for d in (SEATS if s == 'fukuoka' else GK[s]['seats']) if any(m['district'] == d for m in (M if s == 'fukuoka' else GK[s]['members']))] for s in ns}
    total = len(Q) + sum(len(g['questions']) for g in GK.values())
    body = f'''<h1>気になることを、だれが言った?</h1>
{lv('言葉を入れると、国会で話した人や、議会で質問した人が分かります。', f'国会の発言と、{len(ns)}の都道府県議会の質問{total:,}件(2023年6月から)を検索します。並び順は新しい順で、評価は含みません。', cls='lead')}
<form class="find" id="sf"><label>さがす言葉<input id="sq" type="search" placeholder="例: 給食"></label><label>都道府県の議会<select id="sp"><option value="">{len(ns)}つの議会ぜんぶ</option>{"".join(f'<option value="{s}">{n}</option>' for s, n in ns.items())}</select></label><label id="sdl" hidden>地区(しぼりたいとき)<select id="sd"></select></label><button class="btn main">さがす</button></form>
<p class="chips">{''.join(f'<button type="button" data-q="{e(w)}">{e(w)}</button>' for w in TOPICS)}</p>
<p class="go" id="sj" hidden><a class="btn" href="#rkokkai">国会の結果へ</a><a class="btn" href="#rgikai">議会の結果へ</a><a class="btn main" id="skn" href="kuni.html">この言葉の、お金の話を見る</a><a class="btn main" id="sbt" href="baito.html" hidden>バイト代と税金の話を見る</a></p>
<div id="rkokkai">{KOKKAI}</div>
<section id="rgikai"><h2>都道府県の議会の質問</h2><p class="note">議会の質問まで検索できるのは、いまは{len(ns)}の都道府県です。質問の題名だけをさがします。題名に「疑惑」などの言葉があっても、事実と決まったわけではありません。</p><p id="s1" role="status">言葉を入れるか、都道府県をえらんでください。</p><div id="l1"></div></section>
<div data-fk hidden><section><h2>福岡県議会の委員会で話し合ったこと</h2><p id="s4" role="status"></p><ul class="kim" id="l4"></ul></section>
<section><h2>福岡県議会が決めたこと</h2><p id="s3" role="status"></p><ul class="kim" id="l3"></ul></section></div>'''
    body += '<script type="application/json" id="cd">' + json.dumps({s: [ns[s], dd[s]] for s in ns}, ensure_ascii=False) + '</script>'
    body += '<script type="application/json" id="ci">' + json.dumps({c: v[0] for c, v in IINKAI.items()}, ensure_ascii=False) + '</script>'
    page('sagasu.html', '気になることを、だれが言った?', '給食、交通、奨学金。気になる言葉から、議会で質問した人をさがせます。', body)


def quiz():
    body = f'''<h1>6問でわかる、税金と1票</h1><p class="lead">知らなくて当たり前の問題です。1分で終わります。</p>
<div id="qz" aria-live="polite"><noscript><p>クイズを動かすには、ブラウザのJavaScriptをオンにしてください。</p></noscript></div>
<script type="application/json" id="qd">{json.dumps(QUIZ, ensure_ascii=False).replace("</", "<\\/")}</script>'''
    page('quiz.html', '6問でわかる、税金と1票', '都道府県が1万円使うと、いちばん多いのは何? 中学生でも議会にお願いできる? 1分のクイズ。', body, og='og-quiz.png')


def jugyo():
    page('jugyo.html', '授業で使える1枚', '税金の使い道を調べて、自分の言葉で判断する50分の授業。印刷して使える無料の資料。', LESSON)


def about():
    page('about.html', 'このサイトの約束', '中立の守り方、まちがいの直し方、反論の受け付け、使っているデータ。', ABOUT.replace('{REPO}', REPO))


def data():
    os.makedirs(OUT + '/data/manual', exist_ok=True)
    rows = ''
    for n, t, d in DATASETS:
        shutil.copyfile(f'{R}/data/{n}.json', f'{OUT}/data/{n}.json')
        rows += f'<tr><th scope="row">{e(t)}</th><td>{e(d)}</td><td><a href="data/{n}.json">JSON</a>{f""" <a href="data/{n}.csv">CSV</a>""" if n in CSVS else ""}</td></tr>'

    os.makedirs(OUT + '/data/giin', exist_ok=True)
    for s in GK:
        n = next(p['name'] for p in KP if p['slug'] == s)
        shutil.copyfile(f'{R}/data/giin/{s}.json', f'{OUT}/data/giin/{s}.json')
        rows += f'<tr><th scope="row">{n}議会の議員と質問</th><td>議員{len(GK[s]["members"])}人、質問{len(GK[s]["questions"])}件{f"({GIKAIS[s]['span']})" if GIKAIS[s]["span"] else ""}</td><td><a href="data/giin/{s}.json">JSON</a> <a href="data/giin/{s}-members.csv">CSV(議員)</a> <a href="data/giin/{s}-questions.csv">CSV(質問)</a></td></tr>'

    def w(n, head, rs):
        b = io.StringIO()
        c = csv.writer(b, lineterminator='\n')
        c.writerow(head)
        c.writerows(rs)
        with open(f'{OUT}/data/{n}.csv', 'w', encoding='utf-8-sig', newline='') as f:
            f.write(b.getvalue())
    for s, g in GK.items():
        w(f'giin/{s}-members', ['id', '氏名', 'ふりがな', '会派', '選挙区', '当選回数', '委員会等', '元資料'], [[m['id'], m['name'], m['kana'], m['group'], m['district'], m['terms'] or '', ' / '.join(m['posts']), m['url']] for m in g['members']])
        w(f'giin/{s}-questions', ['日付', '種類', '氏名', '会派', '項目', '議員id', '元資料'], [[q['date'], q['kind'], q['name'], q['group'], x, q['member'] or '', q['url']] for q in g['questions'] for x in q['items'] or ['']])
    w('members', ['id', '氏名', 'ふりがな', '会派', '選挙区', '当選回数', '委員会等', '元資料'], [[m['id'], m['name'], m['kana'], m['group'], m['district'], m['terms'], ' / '.join(m['posts']), m['url']] for m in M])
    w('questions', ['日付', '種類', '氏名', '会派', '項目', '議員id', '元資料'], [[q['date'], q['kind'], q['name'], q['group'], x, q['member'] or '', q['url']] for q in Q for x in q['items']])
    w('trips', ['id', '開始', '終了', '行き先', '名称', '総額(円)', '議員旅費(円)', '職員旅費(円)', '委託費(円)', '当初契約額(円)', '公費の議員数', '職員数', '報告書に氏名がある議員', '氏名のない参加議員数', '経費資料', '報告書'],
      [[t['id'], t['start'], t['end'], t['dest'], t['title']] + [t[k] * 1000 if t[k] else '' for k in ('total', 'giin', 'staff', 'itaku', 'first')] + [t['public'] or '', t['nstaff'] or '', ' / '.join(x['name'] for x in t['named']), t['others'], t['cost'] or '', t['report']] for t in T])
    ks = list(SM[0]['items'])
    w('seimu', ['年度', '会派', '収入(円)'] + [k + '(円)' for k in ks] + ['支出合計(円)', '残余(円)', '元資料'], [[s['label'], s['group'], s['income']] + [s['items'][k] for k in ks] + [s['total'], s['rest'], s['url']] for s in SM])
    w('ken', ['都道府県', '人口(2025年1月1日)', '歳出総額(千円)'] + [TSUKAI[k][0] + '(千円)' for k in KA['money']] + ['前回の投票日', '投票率(%)', '次の選挙', '議員定数(2025年7月)', '無投票の議席(2023年4月)', '議会の公式ページ'],
      [[p['name'], p['pop'], p['total']] + [p['money'][k] for k in KA['money']] + [p['last'], p['turnout'], p['next_text'], p['seats'], p['uncontested']['seats'] if p['uncontested'] else '', p['url']] for p in KP])
    w('kousai', ['日付', '種類', '対応', '金額(円)', '内容', '元資料'], [[x['date'], x['kind'], x['by'], '' if x['yen'] is None else x['yen'], x['what'], k['url']] for k in load('kousai.json') for x in k['items']])
    w('iinkai', ['日付', '終わりの日', '委員会', '種類', '内容', '元資料'], [[x['date'], x.get('until', ''), x['committee'], x['kind'], ' / '.join(x['items']), x['url']] for x in load('iinkai.json')])
    w('kimatta', ['日付', '種類', '題名', '元資料'], [[x['date'], x['kind'], x['title'], x['url']] for x in load('kimatta.json')['items']])
    w('prefs', ['議会', '順位', '点数', '領収書ネット公開の点(15点満点)', '2024年度収入(円)', '2024年度支出(円)', '元資料'], [[p['name'], p['rank'], p['score'], p['receipt_net'], p['fy2024']['income'], p['fy2024']['spent'], PF['source']] for p in PF['prefs']])
    body = f'''<h1>データをもらう</h1><p class="lead">このサイトの数字は、すべてファイルで持ち帰れます。無料で、申し込みも不要です。</p>
<div class="scroll"><table class="list"><thead><tr><th>データ</th><th>中身</th><th>ファイル</th></tr></thead><tbody>{rows}<tr><th scope="row">国の事業</th><td>行政事業レビュー2026年度を小さくまとめたもの</td><td><a href="data/rs/projects.json">JSON(約4MB)</a></td></tr></tbody></table></div>
<section><h2>使うときの条件</h2><p>このサイトが作ったデータは、出典として「{SITE}」を書けば、商売にも研究にも使えます(CC BY 4.0)。プログラムはMITライセンスです。元の資料の権利は、それぞれの作成者にあります。</p></section>
<section><h2>AIに読ませるとき</h2><p><a href="llms.txt">llms.txt</a>に、データの場所と項目の意味をまとめています。AIにこのファイルのURLを渡すと、質問に答えやすくなります。</p></section>
<section><h2>直したいとき・足したいとき</h2><p>GitHubで受け付けます。<a href="{REPO}">つくり方とデータの置き場所</a></p></section>'''
    page('data.html', 'データをもらう', '税金の使い道と議員活動のデータを、JSONとCSVで無料配布。AI向けの説明つき。', body)
    with open(OUT + '/llms.txt', 'w', encoding='utf-8', newline='\n') as f:
        f.write(LLMS.replace('{BASE}', BASE).replace('{REPO}', REPO))


def extras():
    for n in ('style.css', 'app.js'):
        shutil.copyfile(f'{S}/{n}', f'{OUT}/{n}')
    os.makedirs(OUT + '/img', exist_ok=True)
    shutil.copyfile(f'{S}/icon.svg', f'{OUT}/img/icon.svg')
    if os.path.isdir(f'{S}/font'):
        shutil.copytree(f'{S}/font', f'{OUT}/font', dirs_exist_ok=True)
    if os.path.isdir(f'{S}/img'):
        for n in os.listdir(f'{S}/img'):
            shutil.copyfile(f'{S}/img/{n}', f'{OUT}/img/{n}')
    os.makedirs(OUT + '/data/rs', exist_ok=True)
    if os.path.exists(f'{R}/public/data/rs/projects.json'):  # 無い環境では docs/ にある前回分をそのまま使う
        shutil.copyfile(f'{R}/public/data/rs/projects.json', f'{OUT}/data/rs/projects.json')
    shutil.rmtree(f'{OUT}/shiryo', ignore_errors=True)  # 取り下げた資料が残らないように、毎回作り直す
    for x in load('library.json', []):
        os.makedirs(f'{OUT}/shiryo/{x["id"]}', exist_ok=True)
        for n in x['files']:
            shutil.copyfile(f'{R}/data/shiryo/{x["id"]}/{n}', f'{OUT}/shiryo/{x["id"]}/{n}')
    head, *ev = ICS.strip().removesuffix('END:VCALENDAR').split('BEGIN:VEVENT')
    assert len(ev) == 2
    for name, part in (('senkyo', ev), ('senkyo-0411', ev[:1]), ('senkyo-0425', ev[1:])):  # 日ごとにも入れられるように
        with open(f'{OUT}/{name}.ics', 'w', encoding='utf-8', newline='') as f:
            f.write((head + ''.join('BEGIN:VEVENT' + x for x in part) + 'END:VCALENDAR').replace('\n', '\r\n') + '\r\n')
    open(OUT + '/.nojekyll', 'w').close()
    page('404.html', 'ページが見つかりません', 'ページが見つかりません。', f'<h1>ページが見つかりません</h1><p>場所が変わったか、アドレスが違うようです。</p><p><a class="btn" href="{BASE}">最初のページへ</a></p>', index=False)
    with open(OUT + '/sitemap.xml', 'w', encoding='utf-8', newline='\n') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{e(u)}</loc></url>\n' for u in PAGES) + '</urlset>\n')
    with open(OUT + '/robots.txt', 'w', newline='\n') as f:
        f.write(f'User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for f in (home, okane, zei, seika, keiyaku, senkyo, koyaku, ken, kokkai, kaigai, seimu, kousai, giin, gikai, kengiin, tohyo, koe, kimatta, onegai, iinkai, kaiji, zenkoku, kuni, baito, sagasu, quiz, jugyo, about, data, extras):
        f()
    print('pages', len(PAGES), '海外合計', f'{SUM * 1000:,}円')
