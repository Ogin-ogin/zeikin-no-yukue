"""長崎県議会の公式ページから data/giin/nagasaki.json を作る。使い方: python -X utf8 scripts/pref/nagasaki.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
S, G = 'nagasaki', 'https://www.nagasakikengikai.jp/'
LIST, ZONE = G + '2010.html', G + '2030.html'
# 選挙区と定数、議員名のよみは、公式ページでは画像の中の文字なので、画像(images/001.png〜016.png、name_*.gif)を見て写した。
SEATS = {'長崎市': 14, '佐世保市・北松浦郡': 9, '島原市': 2, '諫早市': 4, '大村市': 3, '平戸市': 1, '松浦市': 1, '対馬市': 1, '壱岐市': 1,
         '五島市': 1, '西海市': 1, '雲仙市': 2, '南島原市': 2, '西彼杵郡': 2, '東彼杵郡': 1, '南松浦郡': 1}
KANA = dict(x.split('=') for x in '''大倉聡=おおくら さとし,白川鮎美=しらかわ あゆみ,中村泰輔=なかむら たいすけ,川崎祥司=かわさき しょうじ,堀江ひとみ=ほりえ ひとみ,
本多泰邦=ほんだ やすくに,中山功=なかやま こう,中村俊介=なかむら しゅんすけ,ごうまなみ=ごう まなみ,前田哲也=まえだ てつや,坂本浩=さかもと ひろし,
虎島泰洋=とらしま やすひろ,下条博文=しもじょう ひろふみ,赤木幸仁=あかぎ ゆきひと,宮本法広=みやもと のりひろ,山下博史=やました ひろふみ,湊亮太=みなと りょうた,
外間雅広=そとま まさひろ,溝口芙美雄=みぞぐち ふみお,堤典子=つつみ のりこ,田中愛国=たなか あいこく,永安健次=ながやす けんじ,山田朋子=やまだ ともこ,
山本由夫=やまもと よしお,大場博文=おおば ひろふみ,山村健志=やまむら つよし,坂口慎一=さかぐち しんいち,千住良治=せんじゅう よしはる,山口初實=やまぐち はつみ,
松本洋介=まつもと ようすけ,まきやま大和=まきやま やまと,小林克敏=こばやし かつとし,大久保堅太=おおくぼ けんた,石本政弘=いしもと まさひろ,畑島晃貴=はたしま こうき,
鵜瀬和博=うせ かずひろ,清川久義=きよかわ ひさよし,田川正毅=たがわ まさき,徳永達也=とくなが たつや,宅島寿一=たくしま としかず,中島浩介=なかしま こうすけ,
中村一三=なかむら いちぞう,冨岡孝介=とみおか こうすけ,饗庭敦子=あいば あつこ,初手安幸=はつて やすゆき,近藤智昭=こんどう ちあき'''.replace('\n', '').split(','))


def roster():
    ms = []
    b, u = c.get(S, LIST)
    full = {t.replace(' ', ''): t for h, t in c.links(b, u) if '/2010-' in h}  # 「姓 名」の区切り
    b, u = c.get(S, ZONE)
    for p in dict.fromkeys(h.split('#')[0] for h, _ in c.links(b, u) if re.search(r'/2010-\d+\.html', h)):
        h = re.sub(r'(?s)<!--.*?-->', '', c.get(S, p)[0])
        for x in re.split(r'<div id="meibo01-1"', h)[1:]:
            pid = re.search(r'<a id="([\w-]+)"', x)[1]
            t = c.text(x.split('id="meibo01-3"')[0].split('id="meibo01-2"')[1].split('>', 1)[1].rsplit('</div', 1)[0])
            name = re.sub(r'\s+', ' ', c.unicodedata.normalize('NFKC', re.search(r'images/name[^"]*" alt="([^"]*)"', x)[1])).strip()
            name = full.get(name.replace(' ', ''), name)
            m = re.fullmatch(r'(\S+)選挙区 当選(\d+)回 (.+)', t)
            posts = [re.sub(r'(委員会)(副?委員長)$', r'\1(\2)', re.sub(r'\s', '', y)) for y in re.findall(r'[・※]([^<]*?委員(?:会)?(?:副?委員長)?)\s*<', c.unicodedata.normalize('NFKC', x))]
            i = 'kondo_tomoaki' if name == '近藤 智昭' else pid  # もとのページの目印が、ほかの議員と同じになっている
            ms.append(dict(id=i, name=name, kana=KANA[name.replace(' ', '')], group=m[3].strip(), district=m[1], terms=int(m[2]), posts=posts, url=f'{p}#{pid}'))
    return SEATS, ms


def tops(lines):
    """「1.大きい題名」だけをつなげて返す。「(1)小さい題名」は使わない。"""
    out, on = [], False
    for y in lines:
        m = re.match(r'(\d+)[.．、]\s*(.*)', y.strip())
        if m and int(m[1]) == len(out) + 1:
            out.append(m[2])
            on = True
        elif re.match(r'\s*[(（]\s*\d+[)）]|\s*[①-⑳]', y):
            on = False
        elif on and y.strip():
            out[-1] += y.strip()
    return [y for y in (re.sub(r'\s+$', '', y) for y in out) if not re.fullmatch('その他(について)?。?', y)]


def pdf(x, year, url, ms):
    """質問通告一覧表の PDF。左の列(日・名前・会派・方式)が題名の行の前にまざるので、名簿の名前と会派で切り分ける。"""
    names, qs, d, q = {c.key(m['name']): m for m in ms}, [], None, None
    left = '|'.join(re.escape(g) for g in sorted({m['group'] for m in ms}, key=len, reverse=True))
    for y in re.sub('[\U000e0100-\U000e01ef]', '', x).split('\n'):
        if re.search(r'質問通告一覧表|月定例会|^氏 +名|質 問 日|質 問 方 式', y):
            continue
        m = re.match(r'(\d+) *月 *(\d+) *日 *(.*)', y)
        if m:
            d, y = f'{year}-{int(m[1]):02}-{int(m[2]):02}', m[3]
        y = re.sub(r'^\([月火水木金土日]\) *', '', y)
        m = re.match(r'(\D+?) *(1[.．].*)', y)
        k = m and names.get(c.key(m[1]))
        if m and not k:
            print('名簿にない名前', url, y[:40]) if not re.search(left, m[1]) else None
        if k:
            q = dict(date=d, kind='一般質問', name=k['name'], group=k['group'], items=[], url=url, member=k['id'])
            qs.append(q)
            y = m[2]
        y = re.sub(rf'^ *({left}) *(?=$|[\d(])|^【[^】]*】 *', '', y)
        if q:
            q['items'].append(y)
    for q in qs:
        q['items'] = tops(q['items'])
    return qs


def questions(ms):
    ix, qs = {c.key(m['name']): m['id'] for m in ms}, []
    b, u = c.get(S, G + '5000.html', fresh='--fresh' in sys.argv)
    for t in dict.fromkeys(re.search(r'/(\d{4})teirei/', h)[1] for h, _ in c.links(b, u) if re.search(r'/0\d{3}teirei/', h)):
        if not 506 <= int(t) <= 900:
            continue
        year, url, n0 = 2018 + int(t[:2]), G + t + 'teirei/ippan.html', len(qs)
        b, _ = c.get(S, url)
        if not c.rows(b or ''):  # 新しい会は、まだ PDF だけ
            url = G + f'pdf/{t}_ippan.pdf'
            qs += pdf(c.pdf_text(S, url), year, url, ms)
            print(t, 'PDF', len(qs) - n0)
            continue
        d = None
        for r in c.rows(b):
            for x in r[:-2]:
                m = re.search(r'(\d+)月(\d+)日', re.sub(r'\s', '', c.text(x)))
                d = f'{year}-{int(m[1]):02}-{int(m[2]):02}' if m else d
            if len(r) < 2 or not d or not re.search(r'一問一答|一括', c.text(r[-2])):
                continue
            who = [re.sub('[\U000e0100-\U000e01ef]', '', c.text(y)) for y in re.split(r'<br[^>]*>|</p>', r[-2]) if c.text(y)]
            items = tops([c.text(y) for y in re.split(r'<br[^>]*>|</p>', r[-1])])
            qs.append(dict(date=d, kind='一般質問', name=who[0], group=re.sub(r'【.*| ', '', ''.join(who[1:])), items=items, url=url, member=ix.get(c.key(who[0]), '')))
        print(t, len(qs) - n0)
    return qs


def span(qs):
    a, b = min(q['date'] for q in qs), max(q['date'] for q in qs)
    return '{}年{}月から{}年{}月まで'.format(a[:4], int(a[5:7]), b[:4], int(b[5:7]))


if __name__ == '__main__':
    seats, ms = roster()
    qs = questions(ms)
    c.save(S, seats, ms, qs, dict(asof='2026-12-28', span=span(qs), list=LIST, zone=ZONE, unit='回', ex='長崎市、諫早市', how='県議会のサイトの「本会議一般質問」の質問通告から、大きい項目の題名を集めました。2026年9月と11月の会は、PDF の一覧表から集めました。', limit='質問の前に出した予定の題名なので、当日の質問とはちがうことがあります。'))
