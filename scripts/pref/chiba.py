"""千葉県議会。使い方: python -X utf8 scripts/pref/chiba.py"""
from kanto import *
S, H = 'chiba', 'https://www.pref.chiba.lg.jp/gikai/'
Z, L, G = H + 'soumu/giin/senkyoku.html', H + 'giji/giin/giinshoukai/index.html', H + 'giji/gaiyou/'
# 名簿の名前とよみには、姓と名のあいだの空白がない。どこで分けるかの表(姓/せい)。姓と名の区切りは、公式の議席表で確かめた。
SEI = dict(x.split('/') for x in '''阿井/あい 浜田/はまだ 酒井/さかい 川名/かわな 河上/かわかみ 宍倉/ししくら 小高/おだか 本間/ほんま 阿部/あべ 宇野/うの
石橋/いしばし 信田/しだ 佐野/さの 今井/いまい 木下/きした 江野澤/えのさわ 伊藤/いとう 瀧田/たきた 武田/たけだ 實川/じつかわ 関/せき 坂下/さかした 岩井/いわい
三沢/みさわ 中村/なかむら 茂呂/もろ 森/もり 伊豆倉/いずくら 高橋/たかはし 木名瀬/きなせ 宮坂/みやさか 田中/たなか 宮川/みやかわ 松崎/まつざき 渡辺/わたなべ
川村/かわむら 小川/おがわ 鈴木/すずき 鷲見/すみ 野田/のだ 西ケ谷/にしがや 雨宮/あまみや 田畑/たばた 加藤/かとう 竹内/たけうち 入江/いりえ 網中/あみなか 守屋/もりや
菊岡/きくおか 山下/やました 秋山/あきやま 関根/せきね 横山/よこやま 赤間/あかま 秋林/あきばやし 田村/たむら 仲村/なかむら 篠田/しのだ 水野/みずの 谷田川/やたがわ
須永/すなが 石川/いしかわ 保坂/ほさか 丸山/まるやま みわ/みわ 浅野/あさの 西尾/にしお 天野/あまの プリティ/ぷりてぃ 秋葉/あきば 中西/なかにし 折本/おりもと
榎本/えのもと 川口/かわぐち 河野/こうの 栗原/くりはら 松澤/まつざわ'''.split())


def split(name, kana):
    for s in sorted(SEI, key=len, reverse=True):
        if name.startswith(s) and kana.startswith(SEI[s]):
            return f'{s} {name[len(s):]}', f'{SEI[s]} {kana[len(SEI[s]):]}'
    raise SystemExit(f'姓の表にない {name} {kana}')


def members():
    b, u = get(S, Z)
    ms, seats = [], {}
    ds = [(h, t) for h, t in links(b, u) if '/senkyokumap/' in h]
    n = {text(c[0]): int(text(c[1])) for c in rows(b) if len(c) == 2 and re.fullmatch(r'\d+', text(c[1]))}
    for h, d in ds:
        seats[d] = n[d]
        p, _ = get(S, h)
        p = p[p.find('<h1'):]
        us = list(dict.fromkeys(x for x, t in links(p, h) if '/giinshoukai/giin-' in x))
        x = re.search(r'欠員(\d+)名', unicodedata.normalize('NFKC', p))
        assert len(us) == n[d] - int(x[1] if x else 0), (d, us)
        for v in us:
            q, _ = get(S, v)
            f = {text(c[0]): c[1] for c in rows(q) if len(c) == 2}
            assert text(f['選挙区']) == d, (v, text(f['選挙区']), d)
            m = re.match(r'(.+?)\s*\((.+?)\)', text(f['氏名']))
            name, kana = split(m[1].replace(' ', ''), m[2].replace(' ', ''))
            t = re.search(r'\d+', text(f['期数']))
            ms.append(dict(id=v.rsplit('/', 1)[1][:-5], name=name, kana=kana, group=re.sub('議員$', '', text(f['所属会派等'])) if text(f['所属会派等']) == '無所属議員' else text(f['所属会派等']), district=d,
                           terms=int(t[0]) if t else None, posts=[y for _, s in lines(f['所属委員会']) for y in s.split('、') if y], url=v))
    return seats, ms


def questions(ms):
    out, nm = [], {key(m['name']): m['name'] for m in ms}
    for y in (5, 6, 7, 8):
        for mon in (2, 6, 9, 12):
            if (y, mon) == (5, 2):
                continue
            u = f'{G}r{y}/r{y}-{mon}-teirei/shitsumonkoumoku.html'
            b, _ = get(S, u)
            # その定例会の「会派等略称一覧」(PDF): 正式な名前・1字・3字 の順
            ls = [re.sub(r'\s', '', x) for x in pdf_text(S, next(h for h, t in links(b, u) if '略称' in t)).split('\n')]
            ls = [x for x in ls if x]
            ab = {}
            for i, x in enumerate(ls):
                if i + 1 < len(ls) and len(ls[i + 1]) == 1 and len(x) > 1:
                    full = '無所属' if x.startswith('無所属') else x
                    ab[full] = full
                    if i + 2 < len(ls):
                        ab.setdefault(ls[i + 2], full)
            d = None
            for tag, a in re.findall(r'(?s)<(h2|tr)\b[^>]*>(.*?)</\1>', b):
                if tag == 'h2':
                    m = re.search(r'令和(\d+)年(\d+)月(\d+)日', text(a))
                    d = f'{2018 + int(m[1])}-{int(m[2]):02d}-{int(m[3]):02d}' if m else None
                    continue
                c = re.findall(r'(?s)<t[dh][^>]*>(.*?)</t[dh]>', a)
                x = [t for _, t in lines(c[0])] if c else []
                if len(c) != 2 or len(x) != 3:
                    if text(a) and '議員名' not in text(a):
                        print('  よめない行', u, text(a)[:80])
                    continue
                g, n = re.sub(r'[()\s]', '', x[1]), re.sub(r'議員$|\s', '', x[2])
                if g not in ab:
                    print('  会派の略称', u, g)
                it, left = outline(lines(c[1]))
                if left:
                    print('  残り', u, n, left[:3])
                out.append(dict(date=d, kind=x[0], name=nm.get(key(n), n), group=ab.get(g, g), items=it, url=u))
    return out


if __name__ == '__main__':
    seats, ms = members()
    qs = tie(ms, questions(ms))
    save(S, seats, ms, qs, dict(list=L, zone=Z, asof='2026-12-28', unit='期', ex='船橋市', span=span(qs),
         how='県議会のホームページの、定例会ごとの「質問項目」から、代表質問と一般質問の題名を集めました。質問する前に届け出た題名なので、本番とちがうことがあります。', limit=''))
