"""茨城県議会。使い方: python -X utf8 scripts/pref/ibaraki.py"""
from kanto import *
S, B = 'ibaraki', 'https://www.pref.ibaraki.jp/gikai/'
L = B + 'meibo/meibo_1.htm'


def members():
    b, _ = get(S, L)
    ms, seats = [], {}
    for h, sec in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|</main>)', b):
        m = re.match(r'(.+?)選挙区(?:\(欠員(\d+)\))?$', text(h))
        if not m:
            continue
        cards = re.findall(r'(?s)<member-card id="(\w+)"(.*?)</member-card>', sec)
        seats[m[1]] = len(cards) + int(m[2] or 0)  # ページの「定数62人・現員59人」と欠員の数から
        for i, c in cards:
            n = re.search(r'(?s)<member-name>(.*?)</member-name>', c)[1]
            name = text(n)
            kana = ' '.join(re.findall(r'<rt>(.*?)</rt>', n))
            if not kana and re.fullmatch(r'[ぁ-んァ-ヶー ]+', name):  # かなの名前は、そのままひらがなに
                kana = ''.join(chr(ord(x) - 96) if 'ァ' <= x <= 'ヶ' else x for x in name)
            a = [text(x) for x in re.findall(r'(?s)<div[^>]*>(.*?)</div>', re.search(r'(?s)<member-attribution>(.*?)</member-attribution>', c)[1])]
            assert a[0] == m[1] + '選挙区', a
            posts = [x for x in a[3:]] + [re.sub(r' ', '', text(x)) for x in re.findall(r'(?s)<member-committee\d>(.*?)</member-committee\d>', c)]
            ms.append(dict(id=i, name=name, kana=kana, group=a[1], district=m[1], terms=int(re.search(r'\d+', a[2])[0]), posts=[x for x in posts if x], url=f'{L}#{i}'))
    return seats, ms


def questions():
    out = []
    for y in range(5, 9):
        for n in range(1, 5):
            u = f'{B}outline/r{y}/situmon{n}.htm'
            if (y, n) < (5, 2):
                continue
            b, _ = get(S, u)
            for h, sec in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|</main>|$)', b):
                t = text(h)
                m = re.search(r'(\d+)月(\d+)日.*?(代表質問|一般質問).*? (\S+ \S+?) ?議員 ?\((.+?)\)', t)
                if not m:
                    print('  よめない見出し', u, t); continue
                it, left = outline(lines(sec[sec.find('<ol'):]))
                if left:
                    print('  残り', u, t, left[:3])
                out.append(dict(date=f'{2018 + y}-{int(m[1]):02d}-{int(m[2]):02d}', kind=m[3], name=m[4], group=m[5], items=it, url=u))
    return out


if __name__ == '__main__':
    seats, ms = members()
    qs = tie(ms, questions())
    save(S, seats, ms, qs, dict(list=B + 'meibo/index.htm', zone=L, asof='2026-12-28', unit='回', ex='つくば市', span=span(qs),
         how='県議会のホームページの「本会議質問者及び質問項目」から、代表質問と一般質問の題名を集めました。',
         limit='議案だけをたずねる「質疑」は、入っていません。',
         note='2026年12月13日に、県議会の選挙がありました。ここにあるのは、2027年1月7日までが任期の議員です。新しい議員は、県議会の名簿がかわってから入れます。'))
