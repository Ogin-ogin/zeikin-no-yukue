"""富山県議会の公式ページから data/giin/toyama.json を作る。使い方: python -X utf8 scripts/pref/toyama.py"""
import io, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
import parts_chubu as z
S = 'toyama'
B = 'https://www.pref.toyama.jp/0100/gikai'
LIST, ZONE = B + '/members/giin/index_r5.html', B + '/members/kubetu.html'


def members():
    kana = {}
    for r in c.rows(c.get(S, B + '/members/g50on.html')[0]):
        if len(r) >= 2 and re.fullmatch(r'[ぁ-ゖー ]+', c.text(r[-1])):
            kana[c.key(c.text(r[-2]))] = c.text(r[-1])
    b, u = c.get(S, ZONE)
    seats, ms = {}, []
    for h, t in re.findall(r'(?is)<h3[^>]*>(.*?)</h3>\s*(<table.*?</table>)', b):
        m = re.match(r'(.+?)\(定数(\d+)/', c.text(h))
        seats[m[1]] = int(m[2])
        for r in c.rows(t):
            ln = c.links(r[0], u)
            if not ln:
                continue
            url, name = ln[0]
            p, _ = c.get(S, url)
            # 「(氏名)(よみ)」「生年」「選挙区」…の順に段落が並ぶ。委員会の段落だけを読む
            posts = [c.text(x) for q in re.findall(r'(?is)<p[^>]*>(.*?)</p>', p) if '委員会' in q and '<a' not in q for x in re.split(r'(?i)<br\s*/?>', q)]
            ms.append(dict(id=re.search(r'/([^/]+)\.html', url)[1], name=name, kana=kana[c.key(name)], group=c.text(r[1]), district=m[1],
                           terms=int(c.text(r[2])), posts=[x for x in posts if x.replace('委員会副委員長', '委員会').replace('委員会委員長', '委員会').endswith('委員会')], url=url))
    # 議長・副議長は、全議員一覧の「正副議長」の列にある
    for r in c.rows(c.get(S, LIST)[0]):
        if len(r) >= 4 and c.text(r[3]) in ('議長', '副議長'):
            next(m for m in ms if c.key(m['name']) == c.key(c.text(r[1])))['posts'].insert(0, c.text(r[3]))
    return seats, ms


def layout(url):
    """PDFの文字を、紙の上の並びのまま読む(ふつうに取り出すと名前と題名の順がずれる)。"""
    b, _ = c.raw(S, url)
    c.pdf_text(S, url)  # pypdf の場所を用意する
    from pypdf import PdfReader
    return [re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', x)).strip() for p in PdfReader(io.BytesIO(b)).pages for x in p.extract_text(extraction_mode='layout').split('\n')]


def questions():
    qs = []
    b, u = c.get(S, 'https://www.pref.toyama.jp/gikai/outline/khatugentuukoku/index.html')
    for page, t in dict(c.links(b, u)).items():
        if not re.search(r'khatugentuukoku_\d+\.html', page):
            continue
        for url, _ in c.links(*c.get(S, page)):
            if not re.search(r'tuukoku\d+\.pdf', url):
                continue
            ls = [x for x in layout(url) if x]
            head = ' '.join(ls[:4])
            m = re.search(r'(\d+)月(\d+)日\s*\(.\)\s*(代表質問|一般質問)', head)
            if not m:
                assert re.search('予算|総括質問', head), (url, head)
                continue
            d, now = z.day(z.year(head), m[1], m[2]), None
            for i, x in enumerate(ls):
                if i + 1 < len(ls) and re.sub(r'\s', '', ls[i + 1]) == '<発言要旨>':
                    n = re.match(r'(.+?)\s*\((.+?)\)\s*(一括|分割)?$', x)
                    now = [n[1], n[2], []]
                    qs.append(dict(date=d, kind=m[3], name=n[1], group=n[2].replace(' ', ''), items=now[2], url=url))
                elif now and re.sub(r'\s', '', x) != '<発言要旨>':
                    now[2].append(x)
    for q in qs:
        q['items'] = z.outline(q['items'], tight=True)
    return qs


if __name__ == '__main__':
    seats, ms = members()
    qs = z.link(ms, questions())
    c.save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='富山市第1', span='2026年2月から2026年12月まで',
           how='県議会のページにある「質問予定者・発言通告」のPDFから、代表質問と一般質問の題名を集めました。質問の前に出された予定です。2月の総括質問と、予算特別委員会の質問は入れていません。',
           limit='2025年までの質問は、公式のページにもう載っていないので、入っていません。'))
