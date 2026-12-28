"""京都府議会 → data/giin/kyoto.json。使い方: python -X utf8 scripts/pref/kyoto.py"""
import re, sys, unicodedata
from common import get, key, links, pdf_text, save, text
from daimoku import clean, items, lines

S, H, B = 'kyoto', 'https://www.pref.kyoto.jp', 'https://www.pref.kyoto.jp/gikai/'
LIST, ZONE = B + 'shokai/50on.html', B + 'shokai/senkyoku/index.html'
JOREI = B + 'aramashi/reki/documents/26-10-10teisu-jyourei.pdf'


def table(b):
    """rowspan / colspan を広げた表。"""
    out, hold = [], {}
    for tr in re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>', re.sub(r'(?s)<!--.*?-->', '', b)):
        r, n = [], 0
        for at, c in re.findall(r'(?is)<t[dh]\b([^>]*)>(.*?)</t[dh]>', tr):
            while hold.get(n, (0, ''))[0]:
                r.append(hold[n][1]); hold[n] = (hold[n][0] - 1, hold[n][1]); n += 1
            sp = {k.lower(): int(v) for k, v in re.findall(r'(?i)(rowspan|colspan)\s*=\s*"?(\d+)', at)}
            for _ in range(sp.get('colspan', 1)):
                r.append(c); hold[n] = (sp.get('rowspan', 1) - 1, c); n += 1
        while hold.get(n, (0, ''))[0]:
            r.append(hold[n][1]); hold[n] = (hold[n][0] - 1, hold[n][1]); n += 1
        out.append(r)
    return out


def roster():
    j = re.sub(r'[ \n]', '', pdf_text(S, JOREI))
    b, u = get(S, ZONE)
    seats, ms = {}, []
    for v, d in dict((v, t) for v, t in links(b, u) if re.search(r'/senkyoku/[a-z]+/index\.html$', v)).items():
        seats[d] = int(re.search(re.escape(d.removeprefix('京都市')) + r'(?:京都市)?[^0-9]*?の区域(\d+)人', j)[1])
    for v, t in links(*get(S, LIST)):
        m = re.search(r'/senkyoku/([a-z]+)/(\w+)\.html$', v)
        k = re.match(r'(.+?)\s*\((.+?)\)$', t)
        if not m or not k:
            continue
        p = get(S, v)[0]
        p = p[p.index('<h1'):p.index('id="tmp_inquiry"')]
        f = {text(a): z for a, z in re.findall(r'(?s)<t[hd]\b[^>]*>(.*?)</t[hd]>\s*<td\b[^>]*>(.*?)</td>', p)}
        n = re.search(r'(\d+)', text(f['当選回数']))
        ms.append(dict(id=f'{m[1]}-{m[2]}', name=clean(k[1]), kana=k[2], group=text(f['所属会派']), district=text(f['選挙区']), terms=int(n[1]) if n else None,
                       posts=[x for x in lines(f.get('所属委員会等', '')) if not x.startswith('※')], url=v))
        assert key(text(f['氏名'])) == key(k[1]), (t, text(f['氏名']))
    return seats, ms


def questions(ms):
    who = {key(m['name']): m for m in ms}
    qs, log = [], []
    for kind, pg in (('代表質問', 'daihyo'), ('一般質問', 'ippan')):
        for v, t in dict(links(*get(S, B + f'katsudo/tere/shitsumon/{pg}.html'))).items():
            m = re.match(r'令和(\d+)年(\d+)月定例会' + kind + '$', t)
            if not m or (int(m[1]), int(m[2])) < (5, 6):
                continue
            p = get(S, v)[0]
            y, n = 2018 + int(m[1]), 0
            for r in table(p[p.index('<h1'):p.index('id="tmp_inquiry"')]):
                r = r[:5]
                d = re.match(r'(\d+)月(\d+)日', text(r[0])) if r else None
                if len(r) < 5 or not d or text(r[4]) == text(r[0]):
                    if r and '質問日' not in text(r[0]) and len(r) != 2:
                        print('?', t, len(r), [text(x)[:20] for x in r])
                    continue
                g = re.match(r'(.+?)\s*\((.+?)\)', re.sub(r'※[^(]*', '', clean(text(r[4]))))
                it = items(lines(r[2]), log)
                if not g or not it:
                    print('??', t, text(r[4]), it); continue
                n += 1
                w = who.get(key(g[1]))
                qs.append(dict(date=f'{y}-{int(d[1]):02d}-{int(d[2]):02d}', kind=kind, name=w['name'] if w else g[1], group=g[2], items=it, url=v, member=w['id'] if w else ''))
            print(t, n)
    sp = {key(q['name']): q['name'] for q in qs if ' ' in q['name']}
    for q in qs:  # 同じ人の名前は、姓と名のあいだをあけた書き方にそろえる
        q['name'] = sp.get(key(q['name']), q['name'])
    return qs, log


if __name__ == '__main__':
    seats, ms = roster()
    qs, log = questions(ms) if 'roster' not in sys.argv else ([], [])
    if 'log' in sys.argv:
        for x in log: print(x)
        print('名簿にない', {q['name'] for q in qs if not q['member']})
    save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='京都市北区', span='2023年6月から2026年12月まで' if qs else '',
         how='京都府議会のホームページの「代表質問」「一般質問」のページにある、質問の要旨から集めました。', limit=''))
