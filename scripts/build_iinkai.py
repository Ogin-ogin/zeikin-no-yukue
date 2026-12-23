"""委員会の日付ごとの議題を読む。元: data/raw/fukuoka/iinkai/(fetch_iinkai.py が保存)。
陳情などの題名に個人のことが入っていそうな行は載せず、題名を出さない行に置きかえる。"""
import html, json, os, re, sys, unicodedata
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(R, 'data', 'raw', 'fukuoka', 'iinkai')
HEAD = re.compile(r'^令和(\d+)年(\d+)月(\d+)日(.*)$')
RISK = re.compile(r'議員(?:に対する|の辞職|の懲|の処分)|[^\W\d_]{2,6}氏(?:の|に|を|が|は)|懲戒請求|問責|辞職勧告|容疑|告発|逮捕|[母父妻夫娘]\s*[（(]|息子\s*[（(]')
HIDE = '(個人に関わる可能性があるため、題名を載せていません)'
NEW = '(新しい陳情・請願。題名は確認してから載せます)'
ASK = re.compile(r'陳情|請願|求めること')
COUNT = re.compile(r'^.{0,3}(?:請願審査|陳情|請願)[、採決 ]*(?:\d+件)?$')


def lines(s):
    s = re.sub(r'(?is)<br\s*/?>|</(?:p|h\d|li|tr|div)>', '\n', s)
    s = html.unescape(re.sub(r'<[^>]+>', '', s)).replace('\u200b', '').replace('\ufeff', '')
    for x in s.split('\n'):
        x = re.sub(r'[\s\u3000]+', ' ', x).strip()
        if x:
            yield x


def parse(s, name, url):
    i = s.find('id="main_body"')
    j = s.find('main_bodyここまで', i)
    if i < 0 or j < 0:
        raise ValueError(f'本文が見つからない {url}')
    O, cur = [], None
    for x in lines(re.sub(r'(?s)<!--.*?-->', '', s[s.index('>', i) + 1:s.rfind('<!--', i, j)])):
        n = unicodedata.normalize('NFKC', x).replace(' ', '')
        m = HEAD.match(n)
        if m and len(n) < 60 and not re.search(r'開催分', n):
            t = m[4]
            k = '県外視察' if '県外' in t else '海外視察' if '海外' in t else '県内視察' if '視察' in t or '現地' in t else '会議'
            until = re.search(r'(?:から|～|〜|~|及び|・|、)(?:(\d+)月)?(\d+)日', t)
            cur = dict(committee=name, date=f'{2018 + int(m[1])}-{int(m[2]):02d}-{int(m[3]):02d}', kind=k, label=n, items=[], url=url)
            if until:
                cur['until'] = f'{2018 + int(m[1])}-{int(until[1] or m[2]):02d}-{int(until[2]):02d}'
            O.append(cur)
        elif re.fullmatch(r'(令和\S+年開催分)+', n):
            cur = None
        elif cur is not None:
            cur['items'].append(HIDE if RISK.search(x) else x)
    return O


def merge(old, new):
    """自動更新用。取り直したページの分だけ入れ替え、初めて見る陳情・請願の題名は人が見るまで出さない。"""
    seen, urls = {i for x in old for i in x['items']}, {x['url'] for x in new}
    for u in urls:
        if sum(x['url'] == u for x in new) < sum(x['url'] == u for x in old):
            raise ValueError(f'件数が減った {u}')
    for x in new:
        x['items'] = [NEW if ASK.search(i) and i not in seen and not COUNT.match(unicodedata.normalize('NFKC', i)) else i for i in x['items']]
    return order([x for x in old if x['url'] not in urls] + new)


def order(A):
    return sorted(A, key=lambda x: (x['date'], x['committee'], x['kind']), reverse=True)


def build():
    man, A = json.load(open(os.path.join(D, 'index.json'), encoding='utf-8')), []
    for f, v in man.items():
        with open(os.path.join(D, f), encoding='utf-8') as h:
            A += parse(h.read(), v['name'], v['url'])
    A = [x for x in A if x['date'] >= '2023-05']      # 今の任期(2023年春の選挙のあと)
    return order(A)


if __name__ == '__main__':
    A = build()                     # 手で動かすときは全部の題名を出す。陳情の題名は目で確かめること
    p = os.path.join(R, 'data', 'iinkai.json')
    if '--auto' in sys.argv:
        with open(p, encoding='utf-8') as f:
            A = merge(json.load(f), A)
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f:
            if len(A) < len(json.load(f)):
                sys.exit('件数が減ったので、前のデータを残しました')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(A, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('回数', len(A), '行', sum(len(x['items']) for x in A))
