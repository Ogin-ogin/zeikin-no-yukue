"""data/giin/<slug>.json の形と中身を確かめる。使い方: python -X utf8 scripts/pref/check.py <slug>..."""
import collections, json, re, sys, urllib.parse
from pathlib import Path
R = Path(__file__).resolve().parents[2]
KEN = {p['slug']: p for p in json.load(open(R / 'data/ken.json', encoding='utf-8'))['prefs']}
FORBID = re.compile(r'〒|\d{2,4}-\d{2,4}-\d{4}|住所|電話|@|FAX|ファクス')


def check(slug):
    d = json.load(open(R / f'data/giin/{slug}.json', encoding='utf-8'))
    bad, warn = [], []
    sys.path.insert(0, str(R / 'scripts/pref'))
    import copy, hold
    if hold.apply(copy.deepcopy(d)):
        bad.append('今はのせない題名が入っている(python -X utf8 scripts/pref/hold.py)')
    seats, ms, qs, meta = d['seats'], d['members'], d['questions'], d['meta']
    for k in ('list', 'zone', 'how', 'limit', 'span', 'unit', 'ex', 'asof'):
        if k not in meta:
            bad.append(f'meta.{k} がない')
    if sum(seats.values()) != KEN[slug]['seats']:
        warn.append(f"定数の合計 {sum(seats.values())} と ken.json の {KEN[slug]['seats']} がちがう(理由を報告に書く)")
    ids = [m['id'] for m in ms]
    if len(set(ids)) != len(ids) or not all(re.fullmatch(r'[A-Za-z0-9_-]+', i) and i != 'index' for i in ids):
        bad.append('id が重なるか、使えない文字')
    if len({m['name'] for m in ms}) != len(ms):
        warn.append('同じ名前の議員がいる')
    cnt = collections.Counter(m['district'] for m in ms)
    for x, n in cnt.items():
        if x not in seats:
            bad.append(f'seats にない地区 {x}')
        elif n > seats[x]:
            bad.append(f'{x}: 議員{n}人が定数{seats[x]}より多い')
    if len(ms) < 0.9 * KEN[slug]['seats']:
        warn.append('欠員が多い。公式の名簿で人数を確かめたことを報告に書く')
    if not 0.8 * KEN[slug]['seats'] <= len(ms) <= KEN[slug]['seats']:
        bad.append(f"議員 {len(ms)}人 / 定数 {KEN[slug]['seats']}")
    for m in ms:
        if set(m) != {'id', 'name', 'kana', 'group', 'district', 'terms', 'posts', 'url'}:
            bad.append(f'項目がちがう {m.get("name")}'); break
        if not (m['name'] and m['group'] and m['district']) or len(m['name']) > 16 or re.search(r'[<>0-9（(]', m['name']):
            bad.append(f'名前・会派・地区がおかしい {m["name"]!r} {m["group"]!r} {m["district"]!r}')
        if m['kana'] and not re.fullmatch(r'[ぁ-ゖー\s　]+', m['kana']):
            bad.append(f'よみがひらがなでない {m["kana"]!r}')
        if not (m['terms'] is None or isinstance(m['terms'], int) and 0 < m['terms'] < 20):
            bad.append(f'terms {m["terms"]!r}')
        if not m['url'].startswith('http'):
            bad.append(f'url {m["name"]}')
    if sum(1 for m in ms if m['kana']) < len(ms) * .9:
        warn.append('よみがない議員が多い')
    if FORBID.search(json.dumps(ms, ensure_ascii=False).replace('"url"', '')):
        bad.append('連絡先がまざっている')
    mid = set(ids)
    for q in qs:
        if set(q) != {'date', 'kind', 'name', 'group', 'items', 'url', 'member'}:
            bad.append('questions の項目がちがう'); break
        if not re.fullmatch(r'20\d\d-\d\d-\d\d', q['date']) or not '2023-04-01' <= q['date'] <= '2026-12-28':
            bad.append(f'日付 {q["date"]}')
        if q['kind'] not in ('代表質問', '一般質問'):
            bad.append(f'kind {q["kind"]}')
        if q['member'] and q['member'] not in mid:
            bad.append(f'member {q["member"]}')
        if not q['items'] or any(not i or len(i) > 200 or re.search(r'<|�', i) for i in q['items']):
            bad.append(f'items がおかしい {q["date"]} {q["name"]} {q["items"][:2]}')
    if bool(qs) != bool(meta.get('span')):
        bad.append('questions があるときだけ meta.span を書く')
    if not qs:
        warn.append('質問はまだない')
    host = lambda u: '.'.join(urllib.parse.urlsplit(u).hostname.split('.')[-3:])
    hosts = collections.Counter(host(x['url']) for x in ms + qs if x['url'].startswith('http'))
    named = sum(1 for q in qs if q['member'])
    print(f'{slug}: 議員{len(ms)}/{KEN[slug]["seats"]} 地区{len(seats)} 質問{len(qs)}(いまの議員に結びつく{named}) '
          f'{(min(q["date"] for q in qs) + "〜" + max(q["date"] for q in qs)) if qs else ""} {dict(hosts)}')
    for x in warn:
        print('  注意', x)
    for x in bad[:12]:
        print('  NG', x)
    return not bad


if __name__ == '__main__':
    sys.exit(0 if all([check(s) for s in sys.argv[1:]]) else 1)
