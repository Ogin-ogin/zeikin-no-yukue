"""石川県議会の公式ページから data/giin/ishikawa.json を作る。使い方: python -X utf8 scripts/pref/ishikawa.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
import parts_chubu as z
S = 'ishikawa'
B = 'https://www.pref.ishikawa.lg.jp/gikai'
LIST, ZONE = B + '/meibo/20150430.html', B + '/meibo/senkyoku20150430.html'
lines = lambda x: [y for y in (c.text(z) for z in re.split(r'(?i)<br\s*/?>|</p>', x)) if y]


def members():
    kana = {}
    for i, k in re.findall(r'(?s)<a id="(M\d+)"[^>]*>.*?</a>(.*?)</td>', re.sub(r'(?i)</?(span|strong|p|br)[^>]*>', '', c.get(S, LIST)[0])):
        m = re.search(r'\(([ぁ-ゖー ]+)\)', c.text(k))
        kana[i] = m[1].strip() if m else ''
    b, u = c.get(S, ZONE)
    seats, ms, d = {}, [], ''
    for r in c.rows(b):
        if len(r) == 5:
            m = re.match(r'(.+?)\s*\((\d+)人\)', c.text(r[0]))
            if not m:
                continue
            d = m[1]
            seats[d] = int(m[2])
            r = r[1:]
        ln = c.links(r[1], u) if len(r) == 4 else []
        if not ln:
            continue
        i = ln[0][0].split('#')[1]
        ms.append(dict(id=i, name=ln[0][1], kana=kana.get(i, ''), group=''.join(lines(r[2])), district=d, terms=int(c.text(r[0])), posts=lines(r[3]), url=ln[0][0]))
    # 委員会は、選挙区別名簿より新しい「委員会別名簿」から入れる(名簿によって議会運営委員会の人がちがうため)
    com = {}
    for r in c.rows(c.get(S, B + '/meibo/iinkai20150430.html')[0]):
        t = [lines(x) for x in r]
        name = re.match(r'\S*?委員会(?!名)', t[0][0]) if t and t[0] else None
        if not name:
            continue
        for x, role in ((t[-3], '(委員長)'), (t[-2], '(副委員長)'), (t[-1], '')):
            for n in x:
                if '全議員' in n:
                    for m in ms:
                        if '議長' not in m['posts'] and c.key(m['name']) not in (c.key(t[-3][0]), c.key(t[-2][0])):
                            com.setdefault(c.key(m['name']), []).append(name[0])
                elif not n.startswith('('):
                    com.setdefault(c.key(n), []).append(name[0] + role)
    assert set(com) <= {c.key(m['name']) for m in ms}, set(com) - {c.key(m['name']) for m in ms}
    for m in ms:
        m['posts'] = [x for x in m['posts'] if '委員会' not in x] + com.get(c.key(m['name']), [])
    return seats, ms


def questions():
    url = B + '/honkaigi/hatsugen.html'
    b, _ = c.get(S, url)
    y = z.year(c.text(re.search(r'(?is)<h1.*?</h1>', b)[0]))
    qs, d, kind, who = [], None, None, None
    for tag, x in re.findall(r'(?is)<(h2|h3|h4|ol)\b[^>]*>(.*?)</\1>', b):
        t = c.text(x)
        if tag == 'h2':
            m = re.search('代表質問|一般質問', t)
            kind = m[0] if m else None
        elif tag == 'h3':
            m = re.search(r'(\d+)月(\d+)日', t)
            d = z.day(y, *m.groups()) if m else None
        elif tag == 'h4':
            who = re.sub(r'\s*\(.*', '', t)
        elif kind and d and who:
            qs.append(dict(date=d, kind=kind, name=who, group='', items=z.fold([(c.text(i), []) for i in re.findall(r'(?is)<li[^>]*>(.*?)</li>', x)]), url=url))
            who = None
    return qs


if __name__ == '__main__':
    seats, ms = members()
    qs = z.link(ms, questions())
    grp = {m['id']: m['group'] for m in ms}
    for q in qs:  # 発言項目のページには会派がない。名簿と同じ時期の議会なので、名簿の会派を入れる
        q['group'] = grp.get(q['member'], '')
    c.save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='期', ex='金沢市', span='2026年12月',
           how='県議会のページにある、いちばん新しい議会の「発言順位、発言項目及び質疑要旨」から、代表質問と一般質問の題名を集めました。予算委員会の質問は入れていません。',
           limit='2026年9月までの質問は、公式のページに読める形で載っていないので、入っていません。'))
