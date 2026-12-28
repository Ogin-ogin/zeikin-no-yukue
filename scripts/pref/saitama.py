"""埼玉県議会。使い方: python -X utf8 scripts/pref/saitama.py"""
from kanto import *
S, H = 'saitama', 'https://www.pref.saitama.lg.jp/e1601/'
Z, K, G = H + 'gikai-member-senkyoku.html', H + 'gikai-member-kaiha.html', H + 'gikai-gaiyou/'


def groups():
    """会派の短い名前 → 正式な名前、議員の名前 → 会派。"""
    b, _ = get(S, K)
    b = b[b.find('>埼玉県議会会派別議員名簿'):]
    full, who, g = {'無所属': '無所属'}, {}, None
    for m in re.finditer(r'(?s)<a id="\w+" name="(\w+)">(.*?)</p>|<a href="[^"]*gikai-member-list/r5/[^"]*">(.*?)</a>', b):
        if m[1]:
            g = text(m[2]).replace(' ', '')
            x = re.match(r'(.+?)\((.+?)\)$', g)
            if x:
                g, full[x[2]] = x[1], x[1]
        else:
            for n in re.split(r'(?i)<br\s*/?>', m[3]):
                if text(n):
                    who[key(text(n))] = g
    return full, who


def members():
    full, who = groups()
    b, u = get(S, Z)
    ms, seats = [], {}
    for h, t in links(b, u):
        if '/gikai-member-list/r5/' not in h:
            continue
        d = re.sub(r'^[東西南北]第\d+区\s*', '', t)
        p, _ = get(S, h)
        p = re.sub(r'(?s)<!--.*?-->', '', p)
        m = re.search(r'\(定数(\d+)(?:\)\(|、)?(?:欠員(\d+))?\)', text(p[p.find('議員名簿</h2>'):]))
        seats[d] = int(m[1])
        cells = [c for c in re.findall(r'(?s)<td[^>]*>(.*?)</td>', p) if 'speaker_id' in c]
        assert len(cells) == int(m[1]) - int(m[2] or 0), (t, len(cells), m[0])
        for c in cells:
            x = re.match(r'(\S+) (\S+) ([ぁ-んー]+) ([ぁ-んー]+) (\S+) ', text(c))
            name = f'{x[1]} {x[2]}'
            g = who[key(name)]
            assert g == full[x[5]], (name, g, x[5])
            i = re.search(r'discussvision\.net[^"]*?speaker_id=(\d+)', c)
            ms.append(dict(id='v' + i[1], name=name, kana=f'{x[3]} {x[4]}', group=g, district=d, terms=None,
                           posts=[text(y) for y in re.findall(r'(?s)<li[^>]*>(.*?)</li>', c)], url=h))
    return seats, ms, full


def questions(ms, full):
    out, nm = [], {key(m['name']): m['name'] for m in ms}
    for y in (5, 6, 7, 8):
        for mon in ('02', '06', '09', '12'):
            if (y, mon) == (5, '02'):
                continue
            u = f'{G}r0{y}{mon}.html'
            b, _ = get(S, u)
            v = next(h for h, t in links(b, u) if '質疑質問' in t and f'/r0{y}{mon}/' in h)
            p, _ = get(S, v)
            p = p[p.find('<h1'):]
            when, d, kind = {}, None, '一般質問'
            for tag, h, sec in re.findall(r'(?s)<(h[23])[^>]*>(.*?)</\1>(.*?)(?=<h[23]|<div[^>]*id="tmp_contact|お問い合わせ|$)', p):
                t = text(h)
                if tag == 'h2':
                    kind = '代表質問' if '代表質問' in t else '一般質問'
                    continue
                m = re.match(r'(\d+)月(\d+)日', t)
                if m:  # はじめの一覧: 日と、ページの中の番号(#a など)
                    d = f'{2018 + y}-{int(m[1]):02d}-{int(m[2]):02d}'
                    for a, n in re.findall(r'(?s)<a[^>]*href="[^"]*#([^"]+)"[^>]*>(.*?)</a>', sec):
                        n = re.match(r'(.+?)\s*\(', text(n))
                        if n:
                            when[key(n[1])] = d
                    continue
                m = re.match(r'(.+?)\s*\((.+?)\)$', t)
                if not m:
                    if t:
                        print('  よめない見出し', v, t[:50])
                    continue
                k = key(m[1])
                if k not in when:
                    print('  日付がない', v, t); continue
                it, left = outline([(lv, s) for lv, s in lines(sec) if not re.match(r'<.*式>|\([東西南北]第', s)])
                if left:
                    print('  残り', v, t, left[:3])
                out.append(dict(date=when.pop(k), kind=kind, name=nm.get(k, m[1]), group=full.get(m[2], m[2]), items=it, url=v))
            if when:
                print('  項目がない', v, when)
    return out


if __name__ == '__main__':
    seats, ms, full = members()
    qs = tie(ms, questions(ms, full))
    save(S, seats, ms, qs, dict(list=H + 'gikai-member-50on.html', zone=Z, asof='2026-12-28', unit='期', ex='川口市', span=span(qs),
         how='県議会のホームページの「質疑質問・答弁全文」から、代表質問と一般質問の題名を集めました。', limit=''))
