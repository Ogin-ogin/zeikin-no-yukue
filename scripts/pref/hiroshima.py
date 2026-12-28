"""広島県議会の公式ページから data/giin/hiroshima.json を作る。使い方: python -X utf8 scripts/pref/hiroshima.py"""
import re, sys, urllib.parse
from common import get, key, rows, save, text

S = 'hiroshima'
H = 'https://www.pref.hiroshima.lg.jp/site/gikai/'
LIST = H + 'giin-giin-mei.html'
QS = H + 'honkaigi-q-jikou-pquest.html'
DAY = H + 'honkaigi-q-jikou-kaigibetu.html'
z = lambda s: re.sub(r'[\u200b\ufeff]', '', s)


def index():
    """議員別質問事項: {名前: (よみ, 質問事項のページ)}"""
    out = {}
    for r in rows(z(get(S, QS)[0])):
        m = len(r) == 3 and re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', r[0])
        if m:
            out[key(text(m[2]))] = (text(r[1]), urllib.parse.urljoin(QS, m[1]))
    return out


def members():
    KANA = {k: v[0] for k, v in index().items()}
    top = {key(n): t for t, n in re.findall(r'(議長|副議長) (\S+ \S+)', text(re.sub(r'議　長', '議長', get(S, H + 'gikai-gikai-gi.html')[0])))}
    top = {k: t for k, t in top.items() if k in KANA}
    assert sorted(top.values()) == ['副議長', '議長'], top
    b = z(get(S, LIST)[0])
    seats, ms = {}, []
    for h, body in re.findall(r'(?s)<h4\b[^>]*>(.*?)</h4>(.*?)(?=<h4|所属会派）)', b):
        d, n = re.match(r'(.+?)\s*\(定数:(\d+)名\)', text(h)).groups()
        seats[d] = int(n)
        for u, a in re.findall(r'(?s)<a href="/site/gikai/(giin-giinprof[^"]+)\.html"[^>]*>(.*?)</a>', body):
            if not text(a):
                continue
            p = z(get(S, H + u + '.html')[0])
            f = {text(r[0]).replace(' ', ''): r[1] for r in rows(p) if len(r) == 2}
            nm = next((text(r[1]) for r in rows(p) if len(r) == 2 and re.search(r'\(.*[ぁ-ん].*\)', text(r[1]))), '')
            m = re.match(r'(.+?)\s*\((.+?)\)', nm)
            name, kana = m.groups() if m else (text(a), KANA.get(key(text(a)), ''))
            if not kana:  # 名前が画像の人は、その画像の説明(ひらがな)
                kana = next((text(x) for x in re.findall(r'alt="([^"]*)"', p) if re.fullmatch(r'[ぁ-ん]+ [ぁ-ん]+', text(x))), '')
            assert key(name) == key(text(a)) and f['選挙区'] and text(f['選挙区']) == d, (nm, text(a), text(f['選挙区']), d)
            posts = [x for k, v in f.items() if '委員会' in k or k in ('議長', '副議長', '役職') for x in (text(y) for y in re.split(r'(?i)<br\s*/?>|</p>|、|・(?=議会運営)', v)) if x and x not in ('-', '―', 'なし')]
            posts = [top[k] for k in [key(name)] if k in top] + posts
            ms.append(dict(id=u.rsplit('-', 1)[1], name=name, kana=kana, group=text(f['会派']), district=d,
                           terms=int(re.search(r'\d+', text(f['期数']))[0]), posts=posts, url=H + u + '.html'))
            if '-v' in sys.argv:
                print(name, kana, d, ms[-1]['group'], ms[-1]['terms'], posts, [k for k in f])
    return seats, ms


def questions(ms):
    """日付・区分・会派は「本会議の質問者」、題名は「議員別質問事項」から。会議の名前と議員でつなぐ。"""
    b = z(get(S, DAY)[0])
    ix = {key(m['name']): m['id'] for m in ms}
    cache, qs = {}, []
    for cap, tab in re.findall(r'(?s)<table\b[^>]*>\s*<caption>(.*?)</caption>(.*?)</table>', b):
        c = re.search(r'令和(\d+)年(\d+)月(定例会|臨時会)', text(cap).replace(' ', ''))
        if not c:
            print('見出し', text(cap))
        if not c or int(c[1]) < 5 or c[1] == '5' and int(c[2]) < 6:
            continue
        y, ses, d = 2018 + int(c[1]), c[0], None
        for r in rows(tab):
            m = re.match(r'(\d+)月 ?(\d+)日', text(r[0]))
            if m:
                d, r = f'{y}-{int(m[1]):02d}-{int(m[2]):02d}', r[1:]
            if len(r) != 3 or text(r[0]) == '発言者':
                continue
            kind = {'一般': '一般質問', '代表': '代表質問'}.get(text(r[1]).replace('質問', ''))
            if not kind:
                print('とばす', ses, d, [text(x) for x in r])  # 関連質問・質疑など
                continue
            u = urllib.parse.urljoin(DAY, re.search(r'href="([^"]+)"', r[0])[1])
            if u not in cache:
                cache[u] = titles(u)
            got = cache[u].get((ses, kind))
            if not got:
                print('題名がない', ses, kind, text(r[0]), u, [k for k in cache[u]][:4])
                continue
            n = text(r[0])
            qs.append(dict(date=d, kind=kind, name=n, group=re.sub(r' ?\([^()]*\)$', '', text(r[2])), items=got, url=u, member=ix.get(key(n), '')))
    return qs


def titles(u):
    """{(会議, 区分): [大きい項目の題名]}。「(1) …」の小さい項目は入れない。"""
    out, k, ses = {}, None, None
    for r in rows(z(get(S, u)[0])):
        c = [text(x) for x in r]
        c = [re.sub(r'\s', '', c[0])] + c[1:] if c and re.match(r'(令和|平成)[\d元 ]+年[\d ]+月', c[0]) else c
        while c and re.match(r'(令和|平成).{1,2}年\d+月.*会|(代表|一般|関連|質疑)(質問)?$', c[0]):
            if '会' in c[0]:
                ses, k = re.search(r'(令和|平成)(元|\d+)年\d+月(定例会|臨時会)', c[0])[0], None
            else:
                k = (ses, c[0].replace('質問', '') + '質問')
            c = c[1:]
        m = c and k and re.match(r'(\d+)[ .、]*(\D.*)', c[0])
        if m:
            out.setdefault(k, []).append(m[2].strip())
        elif c and k and c[0] and not re.match(r'[(①-⑳ア-ン]', c[0]) and '-v' in sys.argv:
            print('番号なし', u[-24:], k, c[0])
    return out


if __name__ == '__main__':
    seats, ms = members()
    qs = questions(ms)
    save(S, seats, ms, qs, dict(list=LIST, zone=LIST, asof='2026-12-28', unit='期', ex='広島市中区', span='2023年6月から2026年12月まで',
         how='県議会のホームページの「本会議の質問者」と「議員別質問事項」から集めました。番号のついた大きい項目の題名だけを、公式の言葉のままのせています。',
         limit='関連質問と質疑は入れていません。'))
