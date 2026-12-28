"""特定の人の疑いや不祥事を指す題名は、サイトの持ち主が載せると決めるまで、公開するデータに入れない。

common.save() が毎回通すので、取り直しても戻らない。外した題名は data/raw/giin/held.tsv(gitの対象外)で見られる。
制度や対策の話(ハラスメント防止、詐欺対策など)と、組織の問題(警察の不祥事、原発のデータなど)は、ここでは外さない。
    python -X utf8 scripts/pref/hold.py          今あるデータ全部にかける
"""
import glob, json, re, sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]
MARK = '(この題名は、今はのせていません)'
NOTE = '特定の人の疑いや不祥事を指す題名は、今はのせていません(公式のページでは見られます)。'
PAT = re.compile('|'.join((
    r'(知事|市長|町長|首相|総理)(の|による)?.{0,12}(政治資金|疑惑|疑義|問題発言|不適切な言動|パワーハラスメント|パワハラ|任命責任)',
    r'政治資金(問題|をめぐる|に対する知事|収支報告|パーティー)', r'政治資金.{0,12}(偽造|疑)', r'パーティー券', r'裏金', r'選挙資金',
    r'知事後援会', r'贈収賄', r'元職員|元理事長|県民局長|企画理事の|前知事|知事辞職|副知事の任期途中|県幹部|高校教諭|巡査部長|西田氏|グローにかかる性暴力',
    r'自死(事案|事件|問題)|職員の自死(?!対策)|指導死|県庁舎内での死亡|橿原市.{0,6}(虐待|死亡)',
    r'告発文書|文書問題|知事等の不正|知事による告発|知事の違法|秘密漏|情報漏えい事案の真相|第三者委員会(及び|調査)|公益通報に当たら|不正な目的があれば|本県内部調査',
    r'通報事案', r'相次ぐ懲戒|部における不適正事案|県テニス協会', r'肥後の引き倒し|土着の宗教',
)))


def apply(d):
    """題名を置きかえる。外した (日付, 名前, 題名) の一覧を返す。d はその場で書きかわる。"""
    out = []
    for q in d['questions']:
        items = []
        for item in q['items']:
            parts = re.split(r' (?=\d+．)', item)
            if PAT.search(parts[0]):
                out.append((q['date'], q['name'], item))
                items.append(MARK)
                continue
            for i, p in enumerate(parts[1:], 1):
                if PAT.search(p):
                    out.append((q['date'], q['name'], p))
                    parts[i] = re.match(r'\d+．', p).group(0) + MARK
            items.append(' '.join(parts))
        q['items'] = items
    m = d.get('meta') or {}
    if m and any(MARK in i for q in d['questions'] for i in q['items']) and NOTE not in m.get('limit', ''):
        m['limit'] = m.get('limit', '') + NOTE
    return out


def log(slug, out):
    """外したものを、手元だけの一覧に足す(同じ行は1回だけ)。"""
    f = R / 'data/raw/giin/held.tsv'
    f.parent.mkdir(parents=True, exist_ok=True)
    old = f.read_text(encoding='utf-8').splitlines() if f.exists() else []
    new = ['\t'.join((slug, *x)).replace('\n', ' ') for x in out]
    f.write_text('\n'.join(dict.fromkeys(old + new)) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    for path in sorted(glob.glob(str(R / 'data/giin/*.json'))):
        slug = Path(path).stem
        text = open(path, encoding='utf-8').read()
        d = json.loads(text)
        out = apply(d)
        if not out:
            continue
        log(slug, out)
        indent = 1 if text.startswith('{\n ') else None
        new = json.dumps(d, ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'))
        open(path, 'w', encoding='utf-8', newline='\n').write(new)
        print(slug, len(out))
