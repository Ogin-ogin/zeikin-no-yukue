"""香川県議会の公式ページから data/giin/kagawa.json を作る。使い方: python -X utf8 scripts/pref/kagawa.py"""
import re, sys
from common import get, key, links, rows, save, text

S = 'kagawa'
K = 'https://www.pref.kagawa.lg.jp/gikai/meibo/'
LIST, ZONE = K + '1019585/index.html', K + '1027117/index.html'
z = lambda s: re.sub(r'[\u200b\ufeff]', '', s)
# 公式のよみは姓と名の間に空白がないので、姓のよみの切れ目だけをここで決める(よみそのものは公式のまま。合わなければ止まる)
SEI = dict(x.split(':') for x in '''植條:うえじょう 植田:うえた 氏家:うじけ 大山:おおやま 岡野:おかの 尾崎:おざき 鏡原:かがみはら 樫:かし 金藤:かねとう 鎌田:かまだ
川池:かわいけ 小泉:こいずみ 五所野尾:ごしょのお 五味:ごみ 斉藤:さいとう 里石:さといし 白川:しらかわ 城本:しろもと 十河:そごう 田井:たい 武田:たけだ 谷久:たにひさ
都築:つづき 天雲:てんくも 富野:とみの 友枝:ともえだ 新田:にった 花崎:はなざき 平木:ひらき 米田:まいだ 松岡:まつおか 松原:まつばら 松本:まつもと 三木:みき 宮岡:みやおか
宮本:みやもと 森:もり 山田:やまだ 山根:やまね 山本:やまもと'''.split())


def dl(p):
    return {text(a): c for a, c in re.findall(r'(?s)<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>', p)}


def members():
    seats = {}
    for r in rows(get(S, K + '1019581.html')[0]):
        c = [text(x) for x in r]
        if len(c) == 3 and re.fullmatch(r'\d+人', c[2]) and not re.search('計', c[0]):
            seats[c[0]] = int(c[2][:-1])
    formal = {}  # 会派の正式な名前と人数
    for r in rows(get(S, K + '1019583.html')[0]):
        c = [text(x) for x in r]
        if len(c) == 2 and re.fullmatch(r'\d+人', c[1]) and not re.search('計', c[0]):
            formal[c[0]] = int(c[1][:-1])
    chair = {}
    for r in rows(z(get(S, K + '1019628.html')[0])):
        if len(r) == 3 and '(正)' in text(r[1]):
            com = re.sub(r' ?\(\d+名\)', '', text(r[0]))
            for t, n in re.findall(r'\((正|副)\) ?(\S+ \S+)', text(r[1])):
                chair[key(n).replace('籐', '藤'), com] = {'正': '委員長', '副': '副委員長'}[t]
    b, u = get(S, LIST)
    top = {key(n): t for t, n in re.findall(r'(副議長|議長) (\S+ \S+)', text(b[b.rfind('<h1'):b.find('議員一覧</caption')]))}
    ms = []
    for h, t in links(b, u):
        if not re.search(r'/1019585/\d+\.html$', h):
            continue
        name, kana = re.match(r'(.+?)\s*\((.+?)\)', t).groups()
        f = dl(z(get(S, h)[0]))
        name = name.replace(' ', '')
        sei = max((s for s in SEI if name.startswith(s)), key=len)
        assert kana.startswith(SEI[sei]) and len(kana) > len(SEI[sei]) and len(name) > len(sei), (name, kana)
        g = text(f['所属会派'])
        g = next((x for x in formal if x == g or x == '香川県議会' + g or x == g.replace('日本共産党', '日本共産党香川県議会')), g)
        posts = [text(x) for x in re.split(r'(?i)<br\s*/?>|</p>', f['所属委員会']) if text(x)]
        posts = [x + (f'({chair[key(name), x]})' if (key(name), x) in chair else '') for x in posts]
        ms.append(dict(id=re.search(r'(\d+)\.html', h)[1], name=f'{sei} {name[len(sei):]}', kana=f'{SEI[sei]} {kana[len(SEI[sei]):]}', group=g,
                       district=re.sub('選挙区$', '', text(f['選挙区'])), terms=int(re.search(r'\d+', text(f['当選回数']))[0]),
                       posts=[top[k] for k in [key(name)] if k in top] + posts, url=h))
    cnt = {g: sum(m['group'] == g for m in ms) for g in {m['group'] for m in ms}}
    if cnt != formal:
        print('会派の人数', cnt, formal)
    n = sum('委員長)' in x for m in ms for x in m['posts'])
    if n != len(chair) or sorted(top.values()) != ['副議長', '議長']:
        print('役職が合わない', n, chair, top)
    return seats, ms


if __name__ == '__main__':
    seats, ms = members()
    qs = []
    save(S, seats, ms, qs, dict(list=LIST, zone=ZONE, asof='2026-12-28', unit='回', ex='高松市', span='',
         how='香川県議会のホームページには、議員ごとの質問の題名の一覧がのっていません。「県議会だより」のPDFは文字をうまく読み取れず、会議録のサイトは自動では集めないことにしているため、質問はまだ入れていません。',
         limit=''))
