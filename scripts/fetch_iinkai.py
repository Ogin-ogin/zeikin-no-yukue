"""委員会の「審査及び調査の概要」ページを data/raw/fukuoka/iinkai/ に保存する。1ページごとに1秒あける。
引数 --latest をつけると、今年分と特別委員会だけ取り直す。"""
import datetime as dt, json, os, re, sys, time, urllib.request
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = 'https://www.gikai.pref.fukuoka.lg.jp'
OUT = os.path.join(R, 'data', 'raw', 'fukuoka', 'iinkai')
JOUNIN = {'総務企画地域振興委員会': 'list8-24', '厚生環境委員会': 'list25-25', '商工労働委員会': 'list26-26', '農林水産委員会': 'list27-27',
          '県土整備委員会': 'list28-28', '建築都市委員会': 'list29-29', '文教委員会': 'list30-30', '警察委員会': 'list31-31'}
TOKUBETSU = {'空港・交通インフラ調査特別委員会': 'kuukou-koutsu-r05', '子育て支援・人財育成調査特別委員会': 'kosodate-r05', '再生可能エネルギー等調査特別委員会': 'hozen-r05',
             '国際化・多文化共生社会調査特別委員会': 'kokusaika-r05', 'ワンヘルス・地方分権等調査特別委員会': 'onehealth-r05', 'スポーツ立県調査特別委員会': 'sportsrikken-r05'}


def get(p):
    time.sleep(1)
    q = urllib.request.Request(G + p, headers={'User-Agent': 'zeikin-no-yukue/0.1'})
    return urllib.request.urlopen(q, timeout=20).read().decode('utf-8')


def main():
    os.makedirs(OUT, exist_ok=True)
    first = dt.date.today().year if '--latest' in sys.argv else 2023
    idx = [(n, f'/site/iinkai/{s}.html') for n, s in TOKUBETSU.items()]
    for n, s in JOUNIN.items():
        for h, t in re.findall(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', get(f'/site/iinkai/{s}.html')):
            y = re.search(r'令和(\d+)年開催分', re.sub(r'<[^>]+>', '', t))
            if y and 2018 + int(y[1]) >= first:
                idx.append((n, h))
    man = {}
    p = os.path.join(OUT, 'index.json')
    if os.path.exists(p):
        man = json.load(open(p, encoding='utf-8'))
    for n, h in idx:
        f = h.rsplit('/', 1)[1]
        with open(os.path.join(OUT, f), 'w', encoding='utf-8', newline='\n') as o:
            o.write(get(h))
        man[f] = dict(name=n, url=G + h)
    with open(p, 'w', encoding='utf-8', newline='\n') as o:
        json.dump(man, o, ensure_ascii=False, indent=1)
    print('保存', len(idx), '合計', len(man))


if __name__ == '__main__':
    main()
