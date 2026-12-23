"""動作の確認。python -X utf8 scripts/test_all.py"""
import glob, json, os, sys, types, unittest
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + '/scripts')
import daily_update as D
import questions as Q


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


unittest.main(verbosity=1)
