"""佐賀県議会の公式ページから data/giin/saga.json を作る。使い方: python -X utf8 scripts/pref/saga.py"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c
S, G = 'saga', 'https://www.pref.saga.lg.jp/gikai/'
V = 'https://saga-pref.stream.jfit.co.jp/'
FRESH = '--fresh' in sys.argv
LIST = G + 'kiji00366725/index.html'
ROMA = dict(zip('あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんがぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽっゃゅょ',
    'a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho ma mi mu me mo ya yu yo ra ri ru re ro wa o n ga gi gu ge go za ji zu ze zo da ji zu de do ba bi bu be bo pa pi pu pe po t ya yu yo'.split()))


def roma(kana):
    """議員ごとのページがないので、よみをローマ字にして id にする。"""
    s = ''
    for i, x in enumerate(kana):
        if x in 'ゃゅょ':
            s = s[:-1] + ('' if s[-2:-1] in ('h', 'j') and kana[i - 1] in 'しちじ' else 'y') + ROMA[x][1:]
        elif x == 'っ':
            s += ROMA[kana[i + 1]][0]
        else:
            s += ROMA.get(x, '-')
    return s


def c_span(qs):
    a, b = min(q['date'] for q in qs), max(q['date'] for q in qs)
    return '{}年{}月から{}年{}月まで'.format(a[:4], int(a[5:7]), b[:4], int(b[5:7]))


def roster():
    b, _ = c.get(S, LIST)
    seats, ms = {}, []
    for part in re.split(r'(?i)<h2[^>]*>', b)[1:]:
        m = re.match(r'(\S+?)\s*定数\s*(\d+)人', c.text(part.split('</h2>')[0]))
        if not m:
            continue
        seats[m[1]] = int(m[2])
        for r in re.finditer(r'([ぁ-ゖー]+ [ぁ-ゖー]+) (\S+ \S+) ?\((自由民主党(?: ?ネクストさが)?|[^()]+)\) ?\((\d+)期\)', c.text(part)):
            ms.append(dict(id=roma(r[1]), name=r[2], kana=r[1], group=r[3].replace(' ', ''), district=m[1], terms=int(r[4]), posts=[], url=LIST))
    ix = {c.key(m['name']): m for m in ms}
    for k in ('kiji0037495', 'kiji00348154', 'kiji00348160'):
        t = c.text(c.get(S, G + k + '/index.html')[0])
        name = '議会運営委員会' if k == 'kiji0037495' else ''
        for m in re.finditer(r'(\S+委員会) ?\(定数\d+人\)|(委員長|副委員長|委員) (\S+ \S+?) ?\([ぁ-ゖー ]+\) (\S+)', t):
            if m[1]:
                name = m[1].lstrip('◇')
                continue
            x = ix[c.key(m[3])]
            assert x['group'] == m[4], (x, m[0])
            x['posts'].append(name + ('' if m[2] == '委員' else f'({m[2]})'))
    return seats, ms


def questions(ms):
    """佐賀県議会映像配信(県議会のサイトからリンクされている公式の録画サイト)の、議員ごとの質問の一覧。"""
    ix, qs = {c.key(m['name']): m['id'] for m in ms}, []
    b, u = c.get(S, V + '?tpl=gikai_list', fresh=FRESH)
    for h, t in c.links(b, u):
        m = re.fullmatch(r'令和(\d+)年(\d+)月定例会', t)
        if not m or (int(m[1]), int(m[2])) < (5, 6):
            continue
        year = 2018 + int(m[1])
        b, _ = c.get(S, h)
        for url in dict.fromkeys(x for x, y in c.links(b, h) if re.search(r'(代表|一般)質問', y)):
            b, _ = c.get(S, url)
            d = re.search(r'(\d+)月(\d+)日\(.\).*?(代表質問|一般質問)', c.text(re.search(r'(?s)<h2[^>]*>(.*?)</h2>', b)[1]))
            for g, n, x in re.findall(r'(?s)result__item--name">(.*?)<br>(.*?)</span>.*?result__item--text">(.*?)</li>', b):
                items = [re.sub(r'^\d+\. ?', '', c.text(y)) for y in re.split(r'<br[^>]*>', x) if re.match(r'\d+\.', c.text(y))]
                items = [y for y in items if not re.fullmatch(r'その他(について)?', y)]
                name = re.sub(r' ?議員$', '', c.text(n))
                if items and name:
                    qs.append(dict(date=f'{year}-{int(d[1]):02}-{int(d[2]):02}', kind=d[3], name=name, group=c.text(g), items=items, url=url, member=ix.get(c.key(name), '')))
                else:
                    print('項目なし', url, name, c.text(x)[:60])
    return qs


if __name__ == '__main__':
    seats, ms = roster()
    qs = questions(ms)
    c.save(S, seats, ms, qs, dict(list=LIST, zone=LIST, asof='2026-12-28', unit='期', ex='佐賀市、鳥栖市', span=c_span(qs),
        how='県議会のサイトからリンクされている公式の録画サイト「佐賀県議会映像配信」にのっている、議員ごとの質問の題名を集めました。',
        limit=''))
