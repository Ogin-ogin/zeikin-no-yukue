"""愛媛県議会の公式ページから data/giin/ehime.json を作る。使い方: python -X utf8 scripts/pref/ehime.py"""
import re, sys, urllib.parse
from common import get, key, links, rows, save, text

S = 'ehime'
E = 'https://www.pref.ehime.jp/site/gikai/'
LIST = E + '12716.html'
z = lambda s: re.sub(r'[\u200b\ufeff]', '', s)
# 公式のよみは姓と名の間に空白がないので、姓のよみの切れ目だけをここで決める(よみそのものは公式のまま。合わなければ止まる)
SEI = dict(x.split(':') for x in '''松尾:まつお 松下:まつした 大政:おおまさ 中田:なかた 岡田:おかだ 戒能:かいのう 川本:かわもと 菊池:きくち 木村:きむら 笹岡:ささおか 武井:たけい
田中:たなか 西原:にしはら 乗松:のりまつ 檜垣:ひがき 帽子:ぼうし 三宅:みやけ 山﨑:やまさき 越智:おち 小畠:おばたけ 菅:かん 西岡:にしおか 福羅:ふくら 村上:むらかみ 高山:たかやま
中畑:なかはた 毛利:もうり 山本:やまもと 田井野:たいの 高橋:たかはし 大石:おおいし 加藤:かとう 神野:じんの 永易:ながやす 明比:あけひ 塩出:しおで 渡部:わたなべ 西田:にしだ 大西:おおにし
井川:いかわ 石川:いしかわ 鈴木:すずき 兵頭:ひょうどう 新田:にった'''.split())


def members():
    seats = {}
    for r in rows(get(S, E + '14562.html')[0]):
        c = [text(x) for x in r]
        if len(c) == 3 and re.fullmatch(r'\d+人', c[2]):
            seats[c[1]] = int(c[2][:-1])
    b, u = get(S, LIST)
    ms = []
    for h in dict.fromkeys(h for h, t in links(b[b.rfind('<h1'):], u) if t and re.search(r'/gikai/\d+\.html$', h)):
        p = z(get(S, h)[0])
        p = p[p.rfind('<h1'):]
        name = text(p[:p.find('</h1>')])
        f = {text(r[0]): r[1] for r in rows(p) if len(r) == 2}
        kana = re.search(r'\(-?([ぁ-ん ]+)\)', text(p))[1].replace(' ', '')
        sei = name.split(' ')[0]
        assert kana.startswith(SEI[sei]) and len(kana) > len(SEI[sei]), (name, kana)
        posts = [text(x) for x in re.split(r'(?i)<br\s*/?>|</p>|</li>', f['所属委員会等']) if text(x)]
        posts = [re.sub(r'会(副?委員長)$', r'会(\1)', y) for x in posts for y in x.split(' ')]
        posts = [x.replace('地域創生・産業振興', '地方創生・産業振興') for x in posts]  # 1人だけ表記がちがう。委員会名簿では「地方創生」
        ms.append(dict(id=re.search(r'(\d+)\.html', h)[1], name=name, kana=f'{SEI[sei]} {kana[len(SEI[sei]):]}', group=text(f['所属会派']),
                       district=text(f['選挙区']), terms=int(re.search(r'\d+', text(f['当選回数']))[0]), posts=posts, url=h))
    order = list(seats)
    ms.sort(key=lambda m: order.index(m['district']))
    return seats, ms


def questions(ms):
    ix = {key(m['name']): m['id'] for m in ms}
    v, qs = '-v' in sys.argv, []
    b, u = get(S, E + 'list22-86.html')
    for h, t in links(b[b.rfind('<h1'):], u):
        m = re.match(r'第(\d+)回\(令和(\d+)年(\d+)月\)定例会', t)
        if not m or int(m[1]) < 384:  # 384回が、2023年の選挙のあと最初の定例会
            continue
        y = 2018 + int(m[2])
        c, cu = get(S, h)
        lst = next((x for x, w in links(c, cu) if w.startswith('本会議質問者一覧')), None)
        if not lst:
            print('質問者一覧がない', t, h)
            continue
        c, cu = get(S, lst)
        c = z(c)
        n0 = len(qs)
        for tab in re.findall(r'(?s)<table\b.*?</table>', c[c.rfind('<h1'):]):
            for r in rows(tab):
                l = [x for x in links(' '.join(r), cu) if x[1] and re.search(r'/gikai/\d+\.html$', x[0])]
                if not l:
                    continue
                q = person(l[0][0], y, v)
                if not q:
                    print('題名が読めない', t, l)
                    continue
                q['name'], g = l[0][1], [text(x) for x in r]
                i = next(i for i, x in enumerate(g) if key(x) == key(q['name']))
                if key(q['name'])[:2] not in key(q.pop('head')) or g[i + 1].replace(' ', '') != q['group'].replace(' ', ''):
                    print('名前か会派がちがう', t, l[0], q['group'], g)
                q['group'] = g[i + 1].replace(' ', '')
                q['member'] = ix.get(key(q['name']), '')
                qs.append(q)
        if v:
            print(t, lst, len(qs) - n0, sorted({(q['date'], q['kind']) for q in qs[n0:]}), flush=True)
    return qs


def person(u, y, v):
    s = z(get(S, u)[0])
    s = s[s.rfind('<h1'):]
    s = re.sub(r'<a\b[^>]*>[^<]*(?:<[^a/][^<]*)*$', '', s[:s.find('一覧表へ戻る')])
    d = re.search(r'(\d+)月 ?(\d+)日 ?\(.曜日?\) ?(代表質問|一般質問)', text(s))
    w = re.search(r'([^()]*)議員 ?\(([^()]+)\)(?= ?1)', text(s)) or re.search(r'([^()]*?)議員 ?\(([^()]+)\)', text(s))
    if not d or not w:
        return None
    items = []
    body = s[max(s.rfind('</h4>'), s.rfind('</h3>'), 0):]
    for x in (text(k) for k in re.split(r'(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>', body)):
        k = re.match(r'(\d+)[ .、]*(\D.*)', x)
        if k and int(k[1]) == len(items) + 1:
            items.append(k[2].strip())
        elif x and not re.match(r'([(①-⑳]|[ア-ン] )', x) and v:
            print('?', u, x[:80])
    return items and dict(date=f'{y}-{int(d[1]):02d}-{int(d[2]):02d}', kind=d[3], name='', group=w[2], items=items, url=u, member='', head=w[1])


if __name__ == '__main__':
    seats, ms = members()
    qs = questions(ms)
    save(S, seats, ms, qs, dict(list=LIST, zone=LIST, asof='2026-12-28', unit='回', ex='新居浜市', span='2023年6月から2026年12月まで',
         how='県議会のホームページの、定例会ごとの「本会議質問者一覧表」から、議員1人ずつの質問のページを開いて集めました。題名は、公式ページに書かれた質問の文のままです。',
         limit=''))
