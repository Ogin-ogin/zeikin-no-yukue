"""質問一覧ページの読み取り(標準ライブラリだけ)。"""
import html, json, os, re, unicodedata

nk = lambda s: unicodedata.normalize('NFKC', s)
OLD = {'德': '徳', '𠮷': '吉', '藏': '蔵', '髙': '高', '﨑': '崎', '氣': '気', '濵': '浜', '邊': '辺', '邉': '辺', '寬': '寛', '凛': '凜'}


def norm(s):
    s = re.sub(r'[\s\u200b\ufeff]+', '', nk(s))
    return ''.join(OLD.get(c, c) for c in s)


def cell(x):
    x = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</li>', '\n', x)
    x = html.unescape(re.sub(r'<[^>]+>', '', x)).replace('\u200b', '')
    return '\n'.join(y.strip(' \u3000\t\r') for y in x.split('\n') if y.strip(' \u3000\t\r'))


def parse(body, kind, year, url):
    o = []
    for tr in re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>', body):
        c = [cell(x) for x in re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>', tr)]
        i = next((i for i, x in enumerate(c) if re.fullmatch(r'\d+\s*月\s*\d+\s*日.*', nk(x).replace('\n', ''))), None)
        if i is None or len(c) < i + 4:
            continue
        m, d = map(int, re.findall(r'\d+', nk(c[i]))[:2])
        it = [re.sub(r'\s+', ' ', x).strip(' \u3000') for x in re.split(r'(?:^|\n)\s*一[、，]\s*', c[i + 3])]
        it = [x for x in it if x and 'その他県政一般' not in x]
        if it:
            o.append(dict(date=f'{year}-{m:02d}-{d:02d}', kind='代表質問' if kind == 'daihyou' else '一般質問', name=re.sub(r'\s', '', c[i + 2]),
                          group=re.sub(r'\s', '', c[i + 1]), items=it, url=url))
    return o


def merge(R, got, dry=False):
    """取り直したページの分だけ入れ替える。件数が減るときは、読み取り失敗とみて入れ替えない。"""
    p = os.path.join(R, 'data', 'questions.json')
    old = json.load(open(p, encoding='utf-8'))
    idx = {norm(m['name']): m['id'] for m in json.load(open(os.path.join(R, 'data', 'members.json'), encoding='utf-8'))}
    for u in {q['url'] for q in got}:
        a, b = [q for q in old if q['url'] == u], [q for q in got if q['url'] == u]
        if len(b) >= len(a):
            old = [q for q in old if q['url'] != u] + [{**q, 'member': idx.get(norm(q['name']))} for q in b]
        else:
            print('件数が減ったので入れ替えない', u, len(a), '→', len(b))
    old.sort(key=lambda q: q['date'], reverse=True)
    if not dry:
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(old, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return len(old)
