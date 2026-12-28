"""福井県議会の公式ページから data/giin/fukui.json を作る。使い方: python -X utf8 scripts/pref/fukui.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
import parts_chubu as z
S = 'fukui'
B = 'https://www.pref.fukui.lg.jp/doc/gikai-soumu/giinshokai'
LIST, ZONE = B + '/ichiran.html', B + '/senkyokubetsu.html'
lines = lambda x: [y for y in (c.text(z) for z in re.split(r'(?i)<br\s*/?>|</p>', x)) if y]
pid = lambda r, u: next((m[1] for h, _ in c.links(r, u) if (m := re.search(r'/prof-([\w-]+)\.html', h))), None)


def members():
    b, u = c.get(S, LIST)
    posts = {pid(' '.join(r), u): lines(r[3]) for r in c.rows(b) if len(r) >= 4 and pid(' '.join(r), u)}
    b, u = c.get(S, ZONE)
    seats, ms, d = {}, [], ''
    for r in c.rows(b):
        if len(r) != 5:
            continue
        m = re.match(r'(.+?)選挙区\(定員(\d+)\)', c.text(r[0]).replace(' ', ''))
        if m:
            d = m[1]
            seats[d] = int(m[2])
        i = pid(' '.join(r), u)
        if not i:
            continue
        ls = lines(r[2])
        top = [x for x in ls if x in ('議長', '副議長')]
        kana, name = [x for x in ls if x not in top]
        ms.append(dict(id=i, name=name, kana=kana, group=c.text(r[3]), district=d, terms=int(re.match(r'\d+', c.text(r[4]))[0]),
                       posts=top + [x for x in posts[i] if x not in top], url=f'https://www.pref.fukui.lg.jp/doc/036050/giinshokai/prof-{i}.html'))
    return seats, ms


def questions():
    qs, seen = [], set()
    for y in range(2023, 2027):
        b, u = c.get(S, f'https://www.pref.fukui.lg.jp/gikai/shitsumon-chukei/{y}/index.html')
        for url, t in c.links(b, u):
            m = re.search(r'令和\d+年\d+月定例会.*?(\d+)月(\d+)日(代表質問|一般質問)', t)
            if not m or url in seen:
                continue
            seen.add(url)
            d, grp = z.day(z.year(t), m[1], m[2]), ''
            p, _ = c.get(S, url)
            for tr in re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>', re.sub(r'(?s)<!--.*?-->', '', p)):
                cell = re.findall(r'(?is)<t[dh]\b([^>]*)>(.*?)</t[dh]>', tr)
                # 「1 …」で始まるますが質問の項目。その前が説明者、さらに前が氏名
                j = next((j - 1 for j, (_, x) in enumerate(cell) if re.match(r'1(\s+\S|[^\d\s:])', c.text(x)) and len(c.text(x)) > 7), None)
                if not j or j < 1:
                    assert not any('関係部局長' in c.text(x) for _, x in cell), (url, [c.text(x) for _, x in cell])
                    continue
                if j >= 2:  # 会派のますは、同じ会派の人の行をまたぐことがある
                    grp = re.sub(r'〔.*?〕', '', c.text(cell[j - 2][1])).replace(' ', '')
                who = re.sub(r'\s*[〔\[(].*', '', c.text(cell[j - 1][1]))
                qs.append(dict(date=d, kind=m[3], name=who, group=grp, items=z.outline(z.lines(cell[j + 1][1])), url=url))
    return qs


if __name__ == '__main__':
    seats, ms = members()
    qs = z.link(ms, questions())
    c.save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='期', ex='福井市', span='2023年6月から2026年12月まで',
           how='県議会のページにある「質問者・質問項目、録画」から、代表質問と一般質問の題名を集めました。予算決算特別委員会の質問は入れていません。', limit=''))
