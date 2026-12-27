"""国会議員1人ずつの活動の回数。data/raw/kokkai → data/katsudo.json。python -X utf8 scripts/build_katsudo.py
meet=話した会議(司会だけの会議は除く) chair=司会をした会議 q=質問主意書 bill=提出者に名前がある法案 vote=[投票した回数,名簿にいた採決の数](参議院だけ) role=大臣などとして答えた役職"""
import collections, glob, json, os, re, statistics
import fetch_kokkai as F
from build_kokkai import key, rd, txt
R, RAW = F.R, F.RAW
K = json.load(open(R + '/data/kokkai.json', encoding='utf-8'))
MS = K['members']
idx = {(m['house'], key(m['name'])): m['id'] for m in MS}
o = {m['id']: dict(meet=0, chair=0, q=0, bill=0, role=[]) for m in MS}

last = {}
for h in ('衆', '参'):
    house = {'衆': '衆議院', '参': '参議院'}[h]
    for p in glob.glob(f'{RAW}/meet-{h}-*.json'):
        for x in json.load(open(p, encoding='utf-8'))['meetingRecord']:
            sp = [s['speaker'] for s in x['speechRecord'] if s['speaker'] != '会議録情報']
            last[house] = max(last.get(house, ''), x['date'])
            for n in set(sp):
                i = idx.get((house, n))
                if i:
                    o[i]['chair' if n == sp[0] else 'meet'] += 1

for p in sorted(glob.glob(RAW + '/shuisho-*.html')):
    s = rd(p)
    house = '衆議院' if 'SHITSUMON.TEISHUTSUSHA' in s else '参議院'
    names = re.findall(r'(?s)headers="SHITSUMON\.TEISHUTSUSHA"[^>]*>(.*?)</TD>', s) if house == '衆議院' else re.findall(r'(?s)<td[^>]*>([^<]*?君)(?:外[^<]*)?</td>', s)
    c = 0
    for n in names:
        i = idx.get((house, key(re.sub(r'君.*', '', txt(n)))))
        if i:
            o[i]['q'] += 1
            c += 1
    print(os.path.basename(p), house, len(names), c)

nb = 0
for p in glob.glob(RAW + '/keika-*.html'):
    s = rd(p)
    f = {txt(a): txt(b) for a, b in re.findall(r'(?is)<tr[^>]*>\s*<t[dh][^>]*>(.*?)</t[dh]>\s*<t[dh][^>]*>(.*?)</t[dh]>', s)}
    if f.get('議案種類') not in ('衆法', '参法') or f.get('議案提出回次') not in map(str, F.KAI):
        continue
    who = f.get('議案提出者一覧') or f.get('議案提出者', '')
    house = '衆議院' if f['議案種類'] == '衆法' else '参議院'
    hit = [idx.get((house, key(re.sub(r'君.*', '', n)))) for n in who.split(';')]
    nb += any(hit)
    for i in filter(None, hit):
        o[i]['bill'] += 1
print('議員立法', nb)

for m in MS:
    p = f"{RAW}/sp/{m['id']}.json"
    for x in json.load(open(p, encoding='utf-8')).get('speechRecord', []) if os.path.exists(p) else []:
        for w in re.split('・', re.sub(r'（.*?）', '', x['speakerPosition'] or '')) if x['speaker'] == key(m['name']) else []:
            if re.search('大臣|長官|政務官', w) and w not in o[m['id']]['role']:
                o[m['id']]['role'].append(w)
san = [m['id'] for m in MS if m['house'] == '参議院']
for n, i in enumerate(san):
    b = [v['by'][n] for v in K['votes'] if v['by'][n] != '-']
    o[i]['vote'] = [sum(x != 'n' for x in b), len(b)]
mid = {h: {k: statistics.median(o[m['id']][k] for m in MS if m['house'] == h) for k in ('meet', 'q', 'bill')} for h in ('衆議院', '参議院')}
print(mid, last)
for k in ('meet', 'q', 'bill'):
    print(k, [(m['name'], o[m['id']][k]) for m in sorted(MS, key=lambda m: -o[m['id']][k])[:5]], sum(o[m['id']][k] == 0 for m in MS))
print('役職', sum(bool(v['role']) for v in o.values()), collections.Counter(w for v in o.values() for w in v['role']).most_common(8))
json.dump(dict(since='2026-02-18', until=last, mid=mid, members=o), open(R + '/data/katsudo.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
