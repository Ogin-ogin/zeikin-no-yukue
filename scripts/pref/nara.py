"""奈良県議会の公式ページから data/giin/nara.json を作る。使い方: python -X utf8 scripts/pref/nara.py"""
import re, sys
import common as c

S = 'nara'
B = 'https://www.pref.nara.lg.jp/n161/'
LIST, ZONE, GROUP, KANA, SESS = B + 'p114066.html', B + '18534.html', B + '52790.html', B + '52534.html', B + '18579.html'
TODAY = '2026-12-28'


def main_part(b):
    return re.split('id="(?:tmp_inquiry|tmp_wrap_rnavi)"', b[b.index('id="tmp_contents"'):])[0]


def tidy(s):
    """PDFの字づめで入った、日本語の間の空白をとる。"""
    return re.sub(r'(?<=[^\x00-\x7f]) +(?=[^\x00-\x7f])', '', re.sub(r'\s+', ' ', s)).strip()


def members():
    b, _ = c.get(S, B + '18533.html')
    seats = {}
    for r in c.rows(main_part(b)):
        x = [c.text(i) for i in r]
        for n, d, k in zip(x, x[1:], x[2:]):
            if n.isdigit() and k.isdigit() and not d.isdigit():
                seats[int(n)] = (d, int(k))
    seats = {d: k for _, (d, k) in sorted(seats.items())}
    order = [m for m in re.findall(r'/n161/(\d+)\.html', main_part(c.get(S, ZONE)[0]))]
    out = []
    for r in c.rows(main_part(c.get(S, KANA)[0])):
        r = [x for x in r if c.text(x) not in ('あ行', 'か行', 'さ行', 'た行', 'な行', 'は行', 'ま行', 'や行', 'ら行', 'わ行')]
        m = re.search(r'/n161/(\d+)\.html', ' '.join(r))
        if not m:
            continue
        r = r[[i for i, x in enumerate(r) if m[0] in x][0]:]
        name, kana, dist, terms, group = [c.text(x) for x in r[:5]]
        u = B + m[1] + '.html'
        p = main_part(c.get(S, u)[0])
        posts, on = [], False
        for q in c.rows(p):
            q = [c.text(x) for x in q]
            if '所属委員会' in q:
                on = True
                q = q[q.index('所属委員会') + 1:]
            elif any(re.search('連絡先|電話', x) for x in q):
                break
            if on:
                posts += [x for x in q if x and x != 'その他']  # 「その他」は表の見出し
        out.append(dict(id=m[1], name=name, kana=kana, group=group.replace(' ', ''), district=dist.replace(' ', ''),
                        terms=int(re.match(r'(\d+)回', terms)[1]), posts=posts, url=u))
    out.sort(key=lambda m: order.index(m['id']))
    if len(out) != len(set(order)):
        sys.exit(f'人数がちがう {len(out)} {len(set(order))}')
    return seats, out


def questions(ms):
    ids = {c.key(m['name']): m['id'] for m in ms}
    out, seen = [], []
    for u, t in c.links(main_part(c.get(S, SESS)[0]), SESS):
        m = re.search(r'令和(\d+)年(\d+)月(定例会|臨時会)', t)
        if not m or (int(m[1]) + 2018, int(m[2])) < (2023, 5):
            continue
        y = int(m[1]) + 2018
        for pu, pt in c.links(main_part(c.get(S, u)[0]), u):
            d = re.search(r'質問通告書.*?(\d+)月(\d+)日', pt)
            if not d:
                continue
            date = f'{y}-{int(d[1]):02d}-{int(d[2]):02d}'
            seen.append((date, pu))
            kind, cur, who, item = None, None, [], None
            for ln in c.pdf_text(S, pu).split('\n'):
                s = re.sub(r'\s+', ' ', ln).strip()
                z = s.replace(' ', '')
                if '通告書一覧' in z:
                    kind = '代表質問' if '代表' in z else '一般質問'
                    continue
                if not z:
                    item = None
                    continue
                if re.fullmatch(r'\(?\d+番\)?', z):
                    who = [z]
                    item = None
                    continue
                if who:  # 番号のあと、名前と(会派)
                    who.append(z if len(who) > 1 else s)
                    g = ''.join(who[2:])
                    if g.endswith(')'):
                        n = re.sub('[\ue000-\uf8ff\U000e0100-\U000e01ef]', '', who[1]).strip()
                        if not cur or c.key(cur['name']) != c.key(n):
                            cur = dict(date=date, kind=kind, name=n, group=g.strip('()'), items=[], url=pu, member=ids.get(c.key(n), ''))
                            out.append(cur)
                        who = []
                    elif len(who) > 6:
                        sys.exit(f'名前が読めない {pu} {who}')
                    continue
                m2 = re.match(r'(\d{1,2})[ .]+(\S.*)', s)
                if m2 and cur and int(m2[1]) == len(cur['items']) + 1:
                    cur['items'].append(m2[2])
                    item = cur
                    if s.endswith('について'):
                        item = None
                elif item:
                    item['items'][-1] += s
                    if s.endswith('について'):
                        item = None
    for q in out:
        # PDFで字が欠ける2人(「均」「芦」の異体字)は、名簿の名前にそろえる
        n = {'西川': '西川 均', '清友': '芦高 清友'}.get(q['name'] if q['name'] == '西川' else q['name'][-2:])
        if n:
            q['name'], q['member'] = n, ids[c.key(n)]
        q['items'] = [tidy(x) for x in q['items']]
    return out, seen


if __name__ == '__main__':
    seats, ms = members()
    qs, seen = questions(ms)
    if '-v' in sys.argv:
        for q in qs:
            print(q['date'], q['kind'], q['name'], q['group'], q['member'], q['items'])
        print({d for d, _ in seen} - {q['date'] for q in qs})
    ds = sorted(q['date'] for q in qs)
    f = lambda d: f'{d[:4]}年{int(d[5:7])}月'
    c.save(S, seats, ms, qs, dict(
        list=LIST, zone=ZONE, asof=TODAY, unit='回', ex='奈良市・山辺郡', span=f'{f(ds[0])}から{f(ds[-1])}まで',
        how='奈良県議会の公式サイトにある、定例会ごとの「質問通告書」(PDF)から、質問の項目の題名を集めました。質問する前に議会へ出された書類なので、当日の質問とは少しちがうことがあります。',
        limit=''))
