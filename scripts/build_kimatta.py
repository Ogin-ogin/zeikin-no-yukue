"""可決された意見書・決議と、採択された請願の一覧を読む。元: 議会の kaketsu-YY.html(令和YY年)。
議員個人の責任を問う決議は、題名に個人名が入るため載せず、件数だけ数える(運営者の承認があるまで)。"""
import html, json, os, re, sys, unicodedata
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = 'https://www.gikai.pref.fukuoka.lg.jp'
D = os.path.join(R, 'data', 'raw', 'fukuoka', 'kaketsu')


def parse(s, url):
    O, kind = [], None
    for m in re.finditer(r'(?is)<h[2-4][^>]*>(.*?)</h[2-4]>|<caption[^>]*>(.*?)</caption>|<tr\b[^>]*>(.*?)</tr>', s):
        raw = m[3] or m[2] or m[1] or ''
        c = [re.sub(r'\s+', '', html.unescape(re.sub(r'<[^>]+>', '', x))) for x in (re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>', raw) if m[3] else [raw])]
        if c and c[0] in ('意見書', '決議', '請願'):
            kind = c[0]
            continue
        d = re.fullmatch(r'令和(\d+)年(\d+)月(\d+)日', unicodedata.normalize('NFKC', c[-1])) if len(c) > 1 else None
        if d and kind:
            h = re.search(r'href="([^"]+)"', raw)
            O.append(dict(date=f'{2018 + int(d[1])}-{int(d[2]):02d}-{int(d[3]):02d}', kind=kind, title=c[0],
                          url=(h[1] if h[1].startswith('http') else G + h[1]) if h else url))
        elif m[3] and kind and any(c) and '年月日' not in ''.join(c):
            raise ValueError(f'読めない行 {c}')
    return O


def personal(x):
    return x['kind'] == '決議' and re.search(r'議員に対する|議長に対する|辞職勧告|問責', x['title'])


def merge(old, year, got):
    """その年の分だけ入れ替える。件数が減るときは読み取りの失敗とみなして変えない。"""
    keep = [x for x in got if not personal(x)]
    if any(x['date'][:4] != year for x in got) or len(keep) < sum(x['date'][:4] == year for x in old['items']):
        raise ValueError('件数が減った、または別の年が混ざった')
    n = dict(old.get('omitted_by_year', {}))
    n[year] = len(got) - len(keep)
    items = sorted([x for x in old['items'] if x['date'][:4] != year] + keep, key=lambda x: (x['date'], x['kind'], x['title']), reverse=True)
    return dict(items=items, omitted=sum(n.values()), omitted_by_year=n)


if __name__ == '__main__':
    A = dict(items=[])
    for f in sorted(os.listdir(D)):
        s = open(os.path.join(D, f), encoding='utf-8').read()
        o = parse(s, f'{G}/site/honkaigi/kaketsu-{f[:2]}.html')
        print(f, len(o), {k: sum(x['kind'] == k for x in o) for k in ('意見書', '決議', '請願')}, '行', len(re.findall('<tr', s)))
        A = merge(A, str(2018 + int(f[:2])), o)
    json.dump(A, open(os.path.join(R, 'data', 'kimatta.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('掲載', len(A['items']), '省略', A['omitted'])
