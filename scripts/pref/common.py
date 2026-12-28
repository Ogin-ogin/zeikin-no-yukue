"""道府県の議会の公式ページを取って読むための、共通の部品。使い方は README.md。"""
import html, json, os, re, subprocess, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request, urllib.robotparser

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UA = 'zeikin-no-yukue/0.1'
NG_HOSTS = ('dbsr.jp', 'pref.aichi.jp')  # 自動取得しない所
_robots, _last = {}, {}


class Refused(Exception):
    """相手が自動取得を断っている(403 や robots.txt)。回り道をしないで、あきらめる。"""


def _allowed(url):
    p = urllib.parse.urlsplit(url)
    if any(p.hostname == h or p.hostname.endswith('.' + h) for h in NG_HOSTS):
        raise Refused(f'自動取得しない所です: {url}')
    k = f'{p.scheme}://{p.netloc}'
    if k not in _robots:
        r = urllib.robotparser.RobotFileParser()
        try:
            with urllib.request.urlopen(urllib.request.Request(k + '/robots.txt', headers={'User-Agent': UA}), timeout=20) as f:
                r.parse(f.read().decode('utf-8', 'replace').splitlines())
        except urllib.error.HTTPError as x:
            r.parse(['User-agent: *', 'Disallow: /'] if x.code in (401, 403) else [])
        except OSError:
            r.parse([])
        _robots[k] = r
    if not _robots[k].can_fetch(UA, url):
        raise Refused(f'robots.txt で断られています: {url}')


def raw(slug, url, fresh=False, data=None):
    """data/raw/giin/<slug>/ に保存しながら取る。(中身のbytes, 最後のURL)。404 は (b'', url)。同じ所へは1秒あける。"""
    key = re.sub(r'\W', '_', url.split('//', 1)[1] + ('_' + str(data) if data else ''))[-140:]
    d = f'{R}/data/raw/giin/{slug}'
    os.makedirs(d, exist_ok=True)
    p = f'{d}/{key}'
    if os.path.exists(p) and not fresh:
        meta = open(p + '.url', encoding='utf-8').read() if os.path.exists(p + '.url') else url
        return open(p, 'rb').read(), meta
    _allowed(url)
    host = urllib.parse.urlsplit(url).netloc
    for i in range(3):
        time.sleep(max(0, _last.get(host, 0) + 1 - time.time()))
        _last[host] = time.time()
        try:
            body = urllib.parse.urlencode(data).encode() if data else None
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers={'User-Agent': UA}), timeout=40) as r:
                b, u = r.read(), r.geturl()
            break
        except urllib.error.HTTPError as x:
            if x.code in (401, 403):
                raise Refused(f'{x.code} で断られました: {url}')
            if x.code == 404:
                b, u = b'', url
                break
            err = x
        except OSError as x:
            err = x
        time.sleep(3 + i * 3)
    else:
        raise SystemExit(f'取れませんでした {url} {err}')
    open(p, 'wb').write(b)
    open(p + '.url', 'w', encoding='utf-8').write(u)
    return b, u


def get(slug, url, fresh=False, data=None):
    """HTMLを文字にして返す。(本文, 最後のURL)"""
    b, u = raw(slug, url, fresh, data)
    m = re.search(rb'charset=["\']?\s*([\w-]+)', b[:4000])
    enc = (m.group(1).decode().lower() if m else 'utf-8')
    enc = {'shift_jis': 'cp932', 'shift-jis': 'cp932', 'sjis': 'cp932', 'x-sjis': 'cp932', 'windows-31j': 'cp932', 'euc-jp': 'euc_jp'}.get(enc, enc)
    try:
        return b.decode(enc), u
    except (UnicodeDecodeError, LookupError):
        return max((b.decode(e, 'replace') for e in ('utf-8', 'cp932', 'euc_jp')), key=lambda s: -s.count('�')), u


def pdf_text(slug, url):
    """PDFの文字。画像だけのPDFは空になる。pypdf が必要(README)。"""
    b, _ = raw(slug, url)
    if not b.startswith(b'%PDF'):
        return ''
    import io
    sys.path.extend(filter(None, [os.environ.get('PDFPY')]))
    from pypdf import PdfReader
    return unicodedata.normalize('NFKC', '\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(b)).pages))


def text(s):
    """タグを取った文字。"""
    s = re.sub(r'(?is)<(script|style)\b.*?</\1>|<!--.*?-->|<rt>.*?</rt>|<rp>.*?</rp>', '', s)
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', html.unescape(re.sub(r'<[^>]+>', ' ', s)))).strip()


def links(body, base):
    out = []
    for m in re.finditer(r'(?is)<a\b[^>]*?href\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</a>', re.sub(r'(?s)<!--.*?-->', '', body)):
        t = text(m.group(2)) or text(' '.join(re.findall(r'alt="([^"]*)"', m.group(2))))
        out.append((urllib.parse.urljoin(base, html.unescape(m.group(1))), t))
    return out


def rows(body):
    """表の行ごとに、ますの中身(HTML)の一覧。"""
    return [re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>', r) for r in re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>', re.sub(r'(?s)<!--.*?-->', '', body))]


def key(name):
    """名前をつき合わせるための形(空白をとり、異体字をそろえる)。"""
    s = re.sub(r'[\s　・]|議員|君|氏|さん', '', unicodedata.normalize('NFKC', name))
    return s.translate(str.maketrans('﨑髙邊邉齋齊濵濱澤櫻國廣德惠榮條', '崎高辺辺斎斎浜浜沢桜国広徳恵栄条'))


def save(slug, seats, members, questions, meta):
    d = dict(seats=seats, members=members, questions=sorted(questions, key=lambda q: q['date'], reverse=True), meta=meta)
    sys.path.insert(0, f'{R}/scripts/pref')
    import hold
    hold.log(slug, hold.apply(d))
    with open(f'{R}/data/giin/{slug}.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
