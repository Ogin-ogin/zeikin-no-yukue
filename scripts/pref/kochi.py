"""高知県議会の公式ページから data/giin/kochi.json を作る。使い方: python -X utf8 scripts/pref/kochi.py"""
import re, sys, urllib.parse
from common import get, key, links, raw, rows, save, text

S = 'kochi'
K = 'https://gikai.pref.kochi.lg.jp'
LIST, ZONE = K + '/member/categories/', K + '/member/categories/constituency/'
TEISU = 'https://www.pref.kochi.lg.jp/doc/ken-senkyoteisu/'  # 選挙区と定数(県の選挙管理委員会)
z = lambda s: re.sub(r'[\u200b\ufeff]', '', s)
flat = lambda s: re.sub(r'[、・ ]', '', s).replace('檮', '梼')


def members():
    teisu = {}
    for r in rows(get(S, TEISU)[0]):
        c = [text(x) for x in r]
        if len(c) >= 2 and re.fullmatch(r'\d+', c[-1]) and not c[0].startswith('計'):
            teisu[flat(c[-2])] = int(c[-1])
    top = {key(n): t for t, n in re.findall(r'第\d+代(副議長|議長) (\S+ \S+)', text(get(S, K + '/chairman/')[0]))}
    assert sorted(top.values()) == ['副議長', '議長'], top
    seats, ms = {}, []
    b, u = get(S, ZONE)
    for h, t in links(b[b.rfind('<h1'):], u):
        if '/constituency/' not in h or not t.endswith('選挙区'):
            continue
        d = t[:-3]
        seats[d] = teisu[flat(d)]
        c, cu = get(S, h)
        for mu, a, role in re.findall(r'(?s)<a href="(/member/list/\d+/)"[^>]*>(.*?)</a>(.*?)</li>', c[c.rfind('<h1'):]):
            mu, a = K + mu, text(a)
            chair = dict(re.match(r'(.+会)(副?委員長)$', y).groups() for y in text(role).split('・') if y)
            p = z(get(S, mu)[0])
            p = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</dd>|</dt>|</li>|</h\d>', '\n', p[p.rfind('<h1'):])
            x = [text(y) for y in re.split('\n', p[:p.find('<table')])]
            x = [y for y in x if y]
            i = x.index('会派')
            assert x[i - 3] == t and key(x[i - 1]) == key(a) and re.fullmatch(r'[ぁ-んー ]+', x[i - 2]), (x, a)
            j = x.index('委員会')
            posts = [y + (f'({chair.pop(y)})' if y in chair else '') for y in x[j + 1:]]
            assert not chair, (a, chair, posts)
            posts = [top[k] for k in [key(a)] if k in top] + posts
            n = re.search(r'当選回数 (\d+)回', text(p))
            ms.append(dict(id=re.search(r'list/(\d+)/', mu)[1], name=x[i - 1], kana=x[i - 2], group=' '.join(x[i + 1:j]), district=d,
                           terms=int(n[1]) if n else None, posts=posts, url=mu))
    return seats, ms


def speakers(u, y):
    """定例会の概要の日程表から {日付: [(名前, 会派)]}"""
    b = z(get(S, u)[0])
    b = b[b.rfind('<h1'):]
    b = b[:b.find('議決結果一覧</h')]
    mo, d, out = None, None, {}
    for r in rows(b):
        c = [text(x) for x in r]
        i = next((i for i, x in enumerate(c) if re.fullmatch('[日月火水木金土]', x)), None)
        if i and re.fullmatch(r'\d+', c[i - 1]):
            if i > 1 and re.fullmatch(r'\d+', c[i - 2]):
                mo = int(c[i - 2])
            d = f'{y}-{mo:02d}-{int(c[i - 1]):02d}'
        for x in c:
            if '質問者' in x and '一般質問' in x:
                out.setdefault(d, []).extend((n.strip(), g) for n, g in re.findall(r'([^()]+?) ?\(([^()]+)\)', x[x.find('質問者') + 3:]))
    return out


def toc(u):
    """会議録(PDF)の目次の文字。目次が終わる所まで。"""
    import io, os, unicodedata
    sys.path.extend(filter(None, [os.environ.get('PDFPY')]))
    from pypdf import PdfReader
    x = ''
    for p in PdfReader(io.BytesIO(raw(S, u)[0])).pages[:60]:
        t = unicodedata.normalize('NFKC', p.extract_text() or '')
        if '会議録目次' in re.sub(r'\s', '', x) and not re.search(r'\.{6,}', t):
            break
        x += t + '\n'
    x = re.sub(r'(?m)^\s*-\d+-\s*$', '', x)
    return x[x.find('目次'):]


def questions(ms):
    v, qs = '-v' in sys.argv, []
    ix = {key(m['name']): m['id'] for m in ms}
    b, u = get(S, K + '/activity/meeting.html')
    docs = {}
    for yy, body in re.findall(r'(?s)<dt>(.*?)</dt>(.*?)</dl>', re.sub(r'<(dt|dd)\b[^>]*>', r'<\1>', b)):
        m = re.match(r'令和(\d+)年', text(yy))
        for h, t in links(body, u):
            k = re.match(r'(\d+)月定例会', t)
            if m and k:
                docs[int(m[1]), int(k[1])] = h
    b, u = get(S, K + '/minutes/01honkaigiyosan.html')
    pdf = {}
    for h, t in links(b, u):
        m = re.match(r'令和(\d+)年(\d+)月定例会.*本文', t)
        if m:
            pdf.setdefault((int(m[1]), int(m[2])), []).append(h)
    for (r, mo), h in sorted(docs.items()):
        if r < 5 or (r == 5 and mo < 6):
            continue
        who = speakers(h, 2018 + r)
        if (r, mo) not in pdf:
            print('会議録がまだない', r, mo, sum(map(len, who.values())), '人')
            continue
        for p in pdf[r, mo]:
            n = len(qs)
            minutes(p, 2018 + r, who, ix, qs)
            print(f'令和{r}年{mo}月', len(qs) - n, '件 / 日程表の質問者', sum(map(len, who.values())), '人', flush=True)
    return qs


def minutes(p, y, who, ix, qs):
    x = re.sub(r'(?:[.…‥]{3,}[ \n]*)+(\d+)', r'\t\1', toc(p))
    days = re.split(r'第\d+日\((\d+)月(\d+)日\)', x)
    for mo, d, body in zip(days[1::3], days[2::3], days[3::3]):
        date = f'{y}-{int(mo):02d}-{int(d):02d}'
        i = body.find('質疑並びに一般質問')
        if i < 0:
            if who.get(date):
                print('目次に質問がない', date)
            continue
        cur, buf, got = None, '', []
        for ln in body[i:].split('\n')[1:]:
            ln = ln.strip()
            if not ln:
                continue
            buf += ('' if not buf else '\n') + ln
            if '\t' not in ln:
                continue
            e, buf = re.sub(r'\t\d+.*', '', buf), ''
            m = re.match(r'([^\s\d―]{1,8}?)(?:\((.)\))?議員(?:―.*)?$', re.sub(r'\s', '', e)) if not re.match(r'\d', e) else None
            if m:
                if got and got[-1]['sei'] == m[1] + (m[2] or ''):
                    cur = None  # 再質問
                elif any(g['sei'] == m[1] + (m[2] or '') for g in got):
                    cur = None
                else:
                    cur = dict(sei=m[1] + (m[2] or ''), raw=m[1], items=[])
                    got.append(cur)
                continue
            m = re.match(r'(\d+) *(\D[\s\S]*)', e)
            if m and cur is not None and int(m[1]) == len(cur['items']) + 1:
                cur['items'].append(title(m[2]))
            elif m and '-v' in sys.argv:
                print('番号?', date, cur and cur['sei'], repr(e[:60]))
        got = [g for g in got if g['items']]
        w = who.get(date, [])
        if len(got) != len(w):
            print('人数がちがう', date, [g['sei'] for g in got], w)
        for g in got:
            c = [q for q in w if key(q[0]).startswith(key(g['raw'].replace('䬢', '樋')))]
            c = c if len(c) < 2 else [q for q in c if key(q[0])[len(key(g['raw'])):].startswith(g['sei'][-1])]
            if len(c) != 1:
                print('名前が決まらない', date, g['sei'], w)
                continue
            n, grp = c[0]
            qs.append(dict(date=date, kind='一般質問', name=n, group=grp.replace(' ', ''), items=g['items'], url=p, member=ix.get(key(n), '')))


def title(s):
    """行の折り返しをつなぎ、「について」の前のかっこ(細かい内訳)を落とす。"""
    s = re.sub(r'\s*\n\s*', '', s).strip()
    if s.count(' ') > len(s) * .4:  # 1文字ずつ空白が入った行
        s = s.replace(' ', '')
    m = re.match(r'([^(]+)\(.*\)((?:について)?)$', s)
    return (m[1] + m[2]).strip() if m else s


if __name__ == '__main__':
    seats, ms = members()
    qs = questions(ms)
    save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='南国市', span='2023年6月から2026年9月まで',
         how='県議会のホームページにある、本会議の会議録(PDF)の目次から集めました。題名のうしろのかっこに書かれた細かい内訳は、はぶいています。高知県議会では、「質疑並びに一般質問」として行われています。',
         limit='2026年12月の質問は、会議録がまだ出ていないので入っていません。'))
