"""動作の確認。python -X utf8 scripts/test_all.py"""
import contextlib, glob, io, json, os, sys, types, unittest
from pathlib import Path
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + '/scripts')
import daily_update as D
import re
import questions as Q


class Shiryo(unittest.TestCase):
    def test_scan_and_meta(self):
        import add_shiryo
        got = {k for k, _ in add_shiryo.scan('連絡先 a.b@example.jp 092-000-0000 〒812-0000 口座番号 ０９０１２３４５６７８')}
        self.assertEqual(got, {'メールアドレス', '電話番号', '郵便番号', '口座', '携帯番号'})
        self.assertEqual(add_shiryo.scan('2026-03-10に決定。金額は23,207,000円'), [])
        self.assertIn('pref', add_shiryo.check_meta({'pref': 'mars'}, {'fukuoka'}))


class T(unittest.TestCase):
    TXT = 'この資料は旅費の内訳です。' * 20 + '総額 10,600 千円(議員旅費 5,694千円)'

    def res(self, **k):
        return {'kind': '海外活動', 'easy': 'ハワイへ行きました。', 'normal': '', 'about_person': False, 'amounts': [dict(label='総額', written='10,600', quote='総額 10,600 千円')], **k}

    def test_verify_ok(self):
        self.assertEqual(D.verify(self.res(), self.TXT), [])

    def test_verify_wrong_amount(self):
        self.assertTrue(D.verify(self.res(amounts=[dict(label='総額', written='600', quote='総額 10,600 千円')]), self.TXT))

    def test_verify_fake_quote(self):
        self.assertTrue(D.verify(self.res(amounts=[dict(label='x', written='9,999', quote='総額 9,999 千円')]), self.TXT))

    def test_verify_fake_number_in_summary(self):
        self.assertTrue(D.verify(self.res(easy='1,234万円使いました。'), self.TXT))

    def test_image_pdf_goes_to_human(self):
        self.assertTrue(D.verify(self.res(), ''))

    def test_ask_refusal(self):
        c = types.SimpleNamespace(beta=types.SimpleNamespace(messages=types.SimpleNamespace(create=lambda **k: types.SimpleNamespace(stop_reason='refusal', content=[]))))
        self.assertRaises(RuntimeError, D.ask, c, b'%PDF')

    def test_ask_ok(self):
        seen = {}
        def create(**k):
            seen.update(k)
            return types.SimpleNamespace(stop_reason='end_turn', content=[types.SimpleNamespace(type='thinking'), types.SimpleNamespace(type='text', text=json.dumps(self.res()))])
        c = types.SimpleNamespace(beta=types.SimpleNamespace(messages=types.SimpleNamespace(create=create)))
        self.assertEqual(D.ask(c, b'%PDF')['kind'], '海外活動')
        self.assertEqual(seen['messages'][0]['content'][0]['type'], 'document')

    def test_kokkai(self):
        k = json.load(open(R + '/data/kokkai.json', encoding='utf-8'))
        san = [m for m in k['members'] if m['house'] == '参議院']
        self.assertEqual((len(k['members']) - len(san), len(san)), (464, 246))
        self.assertEqual(len({m['id'] for m in k['members']}), 710)
        for v in k['votes']:
            self.assertEqual(len(v['by']), len(san))
            # いまの名簿の人の票は、公式の合計をこえず、差は辞めた人の分だけ
            for c, t in (('a', v['yes']), ('h', v['no'])):
                self.assertTrue(0 <= t - v['by'].count(c) <= 1, v['id'])
        for b in k['bills']:
            self.assertFalse(set(b['yes']) & set(b['no']), b['id'])

    def test_kokkai_yasashii(self):
        L = lambda p: json.load(open(R + '/data/' + p, encoding='utf-8'))
        k, d, y = L('kokkai.json'), L('katsudo.json')['members'], L('manual/kokkai_yoyaku.json')
        for x in k['votes'] + k['bills']:
            self.assertTrue(x.get('easy') and x.get('about'), x['title'])
        ids = {m['id'] for m in k['members']}
        self.assertEqual(set(d), ids)
        self.assertLessEqual(set(y), ids)
        for i, ps in y.items():
            self.assertTrue(d[i]['meet'] + d[i]['chair'] > 0, i)
            for t, u in ps:
                self.assertRegex(u, r'^https://kokkai\.ndl\.go\.jp/txt/\w+/\d+$')
                self.assertLess(len(t), 75)
        for m in k['members']:
            p = f"{R}/data/raw/kokkai/sp/{m['id']}.json"
            if not os.path.exists(p):
                continue
            r = json.load(open(p, encoding='utf-8'))
            if r.get('numberOfRecords', 999) > 100:
                continue
            n = {x['issueID'] for x in r.get('speechRecord', []) if x['speaker'] == m['name'].replace(' ', '')}
            self.assertLessEqual(abs(len(n) - d[m['id']]['meet'] - d[m['id']]['chair']), 1, m['name'])

    def test_links(self):
        L = D.links(D.G + '/site/topics/a.html', '<a href="/uploaded/attachment/1.pdf">答申&amp;<b>PDF</b></a><a href="https://evil.example/x.pdf">x</a>')
        self.assertEqual(L, {D.G + '/uploaded/attachment/1.pdf': '答申&PDF'})

    def test_questions_match_stored(self):
        ps = glob.glob(R + '/data/raw/fukuoka/q/*-*.html')
        if not ps:
            self.skipTest('元ページなし')
        old = json.load(open(R + '/data/questions.json', encoding='utf-8'))
        n = 0
        for p in ps:
            k, t = os.path.basename(p)[:-5].split('-')
            if k == 'saiketsu':
                continue
            u = f'{D.G}/site/honkaigi/{k}-{t}.html'
            g = Q.parse(open(p, encoding='utf-8', errors='replace').read(), k, 2018 + int(t[:2]), u)
            key = lambda q: (q['date'], Q.norm(q['name']), len(q['items']))
            self.assertEqual(sorted(map(key, g)), sorted(key(q) for q in old if q['url'] == u), u)
            n += len(g)
        self.assertEqual(n, len(old))

    def test_kimatta(self):
        import build_kimatta as k
        s = '<table><tr><th>決議</th><th>可決年月日</th></tr><tr><td><a href="/a.html">甲を求める決議</a></td><td>令和8年3月1日</td></tr><tr><td>乙議員に対する問責決議</td><td>令和8年3月1日</td></tr></table>'
        o = k.parse(s, 'u')
        self.assertEqual([(x['date'], x['kind']) for x in o], [('2026-03-01', '決議')] * 2)
        m = k.merge(dict(items=[]), '2026', o)
        self.assertEqual((len(m['items']), m['omitted']), (1, 1))
        self.assertNotIn('乙', str(m))
        with self.assertRaises(ValueError):
            k.merge(m, '2026', [])

    def test_iinkai(self):
        import build_iinkai as b
        h = lambda x: f'<div id="main_body"><h2>令和8年2月4日から5日（県内視察調査）</h2><p>図書館</p><h2>令和8年1月8日（閉会中）</h2><p>1　陳情　1件<br />・{x}</p></div><!-- main_bodyここまで -->'
        a = b.parse(h('道路に関する陳情'), '甲委員会', 'u')
        self.assertEqual([(x['date'], x.get('until'), x['kind']) for x in a], [('2026-02-04', '2026-02-05', '県内視察'), ('2026-01-08', None, '会議')])
        self.assertEqual(a[1]['items'], ['1 陳情 1件', '・道路に関する陳情'])
        self.assertIn(b.HIDE, b.parse(h('母（山田花子）に関する陳情'), '甲委員会', 'u')[1]['items'])
        m = b.merge(a, b.parse(h('新しい題名の陳情'), '甲委員会', 'u'))
        self.assertEqual(m[1]['items'], ['1 陳情 1件', b.NEW])
        with self.assertRaises(ValueError):
            b.merge(a, m[:1])

    def test_outline(self):
        from build_giin import outline
        self.assertEqual(outline(['1.賃上げの促進', '2.社会保障の負', '担軽減', '(1)医療費助', '成の拡充', '(2)緊急支援', '3.', 'IRの広報']),
                         ['賃上げの促進', '社会保障の負担軽減 1．医療費助成の拡充 2．緊急支援', 'IRの広報'])
        self.assertEqual(outline(['1.成長 戦略', '(4)', '<1>協業促進', '<2>海外企業']), ['成長戦略 4．協業促進・海外企業'])

    def test_pref_giin(self):
        sys.path.insert(0, f'{R}/scripts/pref')
        import check
        for f in Path(R, 'data', 'giin').glob('*.json'):
            if 'meta' in json.load(open(f, encoding='utf-8')):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    ok = check.check(f.stem)
                self.assertTrue(ok, out.getvalue())

    def test_giin_data(self):
        for k, seats in (('tokyo', 127), ('kanagawa', 105), ('osaka', 79)):
            d = json.load(open(f'{R}/data/giin/{k}.json', encoding='utf-8'))
            ids = {m['id'] for m in d['members']}
            self.assertEqual(sum(d['seats'].values()), seats)
            self.assertTrue(all(q['member'] in ids | {None} and re.fullmatch(r'20\d\d-\d\d-\d\d', q['date']) for q in d['questions']))
            self.assertNotRegex(json.dumps(d, ensure_ascii=False), r'〒|\d{2,4}-\d{3,4}-\d{4}')
class Okane(unittest.TestCase):
    """お金・公約・選挙の手書きデータと集計"""
    J = staticmethod(lambda n: json.load(open(f'{R}/data/{n}.json', encoding='utf-8')))

    def test_okane_kind_and_odd(self):
        import build_okane as B
        v = lambda what, how: {'d': [(what, 0, how)], 'role': ''}
        self.assertEqual(B.kind(v('広報の業務', '補助金等交付')), 'hojo')
        self.assertEqual(B.kind(v('広報の業務', '一般競争契約')), 'pr')
        self.assertEqual(B.kind(v('調査', '一般競争契約')), 'other')
        big, ok = {'id': '1', 'y': 2 * 10**9}, {'id': '1', 'y': 9 * 10**8}
        self.assertEqual(B.odd([big, ok], {'1': 10**8}), [big])
        self.assertEqual(B.odd([big], {}), [])
        o = self.J('okane')
        for a in o['ad']:
            self.assertEqual(a['total'], a['pr'] + a['hojo'] + a['other'], a['name'])
        self.assertTrue(all(d['yen'] > d['spent'] * 10 for d in o['dropped']))
        self.assertFalse({(j['id'], j['yen']) for a in o['big'] for j in a['jobs']} & {(d['id'], d['yen']) for d in o['dropped']})

    def test_keiyaku(self):
        o, l = self.J('keiyaku'), self.J('keiyaku_list')
        for v in o['ai'] + o['ad']:
            if 'uchi' in v:
                self.assertLessEqual(abs(sum(v['uchi'].values()) - v['y']), v['y'] * .02, v['name'])
        # 桁まちがいの疑いがある行(みずほ149.8億円など)が、集計に戻っていないこと
        self.assertFalse([r for r in l['rows'] if r[7] == '1543' and r[2] > 10**9])
        self.assertFalse([t for t in o['money']['1543']['to'] if t[1] > 10**9])
        for k in o['stat'].values():
            self.assertTrue(0 < k['one'] < k['n'] and k['one_yen'] < k['yen'])
        self.assertTrue(all(r[2] >= 10**8 and r[3] in l['how'] for r in l['rows']))

    def test_kouka(self):
        for i, k in self.J('manual/kouka')['items'].items():
            a, b = (float(re.match(r'[\d.]+', k[x])[0]) for x in ('goal', 'now'))
            self.assertEqual(k['ok'], b <= a if k['less'] else b >= a, i)

    def test_ken_prev(self):
        d = self.J('ken')
        self.assertAlmostEqual(d['all']['prev']['total'] / 1e9, 56.6, 1)  # 総務省の発表 56.6兆円
        self.assertLess(abs(sum(p['prev']['total'] for p in d['prefs']) - d['all']['prev']['total']), 50)

    def test_ketsuron(self):
        t = open('docs/kokkai/saiketsu.html', encoding='utf-8').read()
        k = self.J('kokkai')
        self.assertEqual(t.count('参議院で、認められなかった'), sum(v['yes'] <= v['no'] for v in k['votes']))
        self.assertEqual(t.count('衆議院で、認められなかった'), sum(b['result'] == '否決' for b in k['bills']))
        c = open('docs/senkyo.ics', encoding='utf-8').read()
        self.assertIn('20270411', c)
        self.assertIn('20270425', c)

    def test_touron(self):
        # 討論での賛成・反対が、採決の記録と合うか
        k, t = self.J('kokkai'), self.J('manual/touron')['laws']
        V, B = {v['id']: v for v in k['votes']}, {b['id']: b for b in k['bills']}
        for i, x in t.items():
            for v in x['voices']:
                p = re.sub(r'\(.*', '', v['party'])
                if i in B:
                    self.assertIn(p, B[i]['yes' if v['side'] == '賛成' else 'no'], i)
                else:
                    g = next(g for g in V[i]['groups'] if g[0] == p)
                    self.assertGreater(g[1 if v['side'] == '賛成' else 2], g[2 if v['side'] == '賛成' else 1], i)

    def test_mae(self):
        m = self.J('manual/mae')
        self.assertTrue(all(len(x['rows']) == 2 and all(r['en'] > 0 for r in x['rows']) for x in m['mae']))
        self.assertTrue(all(x['en'] > 10**9 for x in m['nagai']))

    def test_fukame(self):
        sys.path.insert(0, R + '/site')
        from topics import TREE
        ids = {i for *_, ss in TREE for _, ts in ss for t in ts for i, _ in t[3]}
        for i, x in self.J('manual/fukame')['items'].items():
            self.assertIn(i, ids)
            self.assertTrue(x['lines'] and x['src'])

    def test_topics(self):
        sys.path.insert(0, R + '/site')
        from topics import TREE
        with open(f'{R}/docs/data/rs/projects.json', encoding='utf-8') as f:
            P = {x[0]: x for x in json.load(f)['rows']}
        T = [t for a in TREE for s in a[3] for t in s[1]]
        ids = [i for t in T for i, _ in t[3]]
        self.assertGreaterEqual(len(T), 100)
        self.assertEqual(len(T), len({t[0] for t in T}))
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertTrue(P[i][3], i)  # 2025年度に使った額が必ずある
            self.assertTrue(not P[i][4] or P[i][3] < P[i][4] * 10**3, i)

    def test_seika(self):
        sys.path.insert(0, R + '/site')
        from topics import TREE
        from seika import bun, fv, graph
        with open(f'{R}/data/seika.json', encoding='utf-8') as f:
            D = json.load(f)
        with open(f'{R}/data/manual/seika.json', encoding='utf-8') as f:
            M = json.load(f)
        T = {t[0] for a in TREE for s in a[3] for t in s[1]}
        self.assertEqual(T, set(D['topics']))  # どの使い道の話にも「よくなった?」のページがある
        for t in T:
            self.assertTrue(os.path.exists(f'{R}/docs/seika/{t}.html'), t)
        for k, v in D['series'].items():
            years = [y for y, _ in v['points']]
            self.assertEqual(years, sorted(set(years)), k)
            self.assertTrue(all(x >= 0 for _, x in v['points']), k)
            self.assertTrue(v['src'][1].startswith('https://'), k)
            if 'points' in M['series'][k]:  # 手で写した数字は、作り直し忘れがないこと
                self.assertEqual(M['series'][k]['points'], v['points'], k)
            self.assertNotIn('nan', (graph(v) or '').lower().replace('nendo', ''), k)
            self.assertTrue(bun(v).endswith('。'), k)
        for m in D['topics'].values():
            self.assertTrue(all(k in D['series'] for k in m.get('s', [])))
            self.assertTrue(all(k in D['surveys'] for k in m.get('v', [])))
        self.assertEqual(fv(686173, '人'), '68.6万人')
        self.assertEqual(fv(1901440, '人'), '190万人')

    def test_koyaku(self):
        ids = {v['id'] for v in self.J('kokkai')['votes']}
        for p in self.J('manual/koyaku')['parties']:
            for i in p['items']:
                self.assertIn(i['s'], (0, 1, 2, 3))
                if i['s']:
                    self.assertTrue(i['src'], i['easy'])  # できた・途中には必ず元の資料
                if p['side'] == '与党':
                    self.assertIsNone(i['bill'])
                if (i['src'] or '').startswith('v:'):
                    self.assertIn(i['src'][2:], ids)
                # やさしい文に、説明のない専門用語を出さない
                self.assertIsNone(re.search('三文書|対外情報|法制化|再エネ賦課金|給付付き|典範|発議|撤廃|歳費', i['easy'] + i['now']), i['easy'])

    def test_shi(self):
        d = self.J('shi')
        self.assertEqual(d['all'], 1741)
        self.assertEqual(len({(k, x[0]) for k, v in d['prefs'].items() for x in v}), sum(map(len, d['prefs'].values())))
        self.assertTrue(all(x[1] or x[2] for v in d['prefs'].values() for x in v))

    def test_kashi(self):
        d = self.J('kashi')
        self.assertEqual(len(d['prefs']), 47)
        for k in ('shakkin', 'tokubetsu', 'chokin'):
            self.assertEqual(sum(x[k] for x in d['prefs'].values()), d['all'][k])
        for x in d['prefs'].values():
            self.assertEqual(x['chokin'], x['zaisei'] + x['gensai'] + x['sonota'])
            self.assertLessEqual(x['tokubetsu'], x['shakkin'])

    def test_senkyo(self):
        t = self.J('manual/senkyo')['terms']
        for a, b in zip(t, t[1:]):
            self.assertEqual(a['to'], b['frm'])
        for x in t:
            for w in x['laws']:
                self.assertTrue(x['frm'] <= w[1] <= (x['to'] or '9999'), w[0])
                self.assertTrue(w[3] != 1 or w[6], w[0])

    def test_yosan(self):
        for g in self.J('manual/okane_yosan')['groups']:
            for n, v, d, note, orig, pdf in g['rows']:
                self.assertTrue(isinstance(v, int) and v > 0 and orig and pdf.endswith('.pdf'), n)




unittest.main(verbosity=1)
