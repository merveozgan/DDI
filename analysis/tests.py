from django.contrib.auth.models import User
from django.test import TestCase


class PagesTests(TestCase):
    def test_public_pages(self):
        for url in ['/drugs/', '/drugs/DB00515/']:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_protected_pages(self):
        for url in ['/analysis/', '/results/', '/history/']:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn('/accounts/login/', r['Location'])
        self.client.force_login(User.objects.create_user('u', password='x'))
        for url in ['/analysis/', '/results/', '/history/']:
            self.assertEqual(self.client.get(url).status_code, 200, url)


class DrugApiTests(TestCase):
    def test_health(self):
        self.assertEqual(self.client.get('/api/health/').json()['status'], 'ok')

    def test_list_and_search(self):
        self.assertEqual(len(self.client.get('/api/drugs/').json()['results']), 10)
        r = self.client.get('/api/drugs/?q=cispl').json()['results']
        self.assertEqual([d['drug_id'] for d in r], ['DB00515'])
        self.assertEqual(r[0]['drug_class'], 'Platinum-based antineoplastic')
        self.assertEqual(self.client.get('/api/drugs/?q=c').status_code, 400)

    def test_detail(self):
        self.assertEqual(self.client.get('/api/drugs/DB00515/').json()['name'], 'Cisplatin')
        r = self.client.get('/api/drugs/DB99999/')
        self.assertEqual((r.status_code, r.json()['error']['code']), (404, 'UNKNOWN_DRUG'))


class PredictApiTests(TestCase):
    def post(self, body, raw=False):
        if raw:
            return self.client.post('/api/predict/', body, content_type='application/json')
        return self.client.post('/api/predict/', {'drugs': body}, content_type='application/json')

    def code(self, r):
        return r.status_code, r.json()['error']['code']

    def test_success(self):
        r = self.post(['DB00515', 'DB00531', 'DB00904'])
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(len(data['pairs']), 3)
        self.assertEqual(data['model_version'], 'mock')

    def test_errors(self):
        self.assertEqual(self.code(self.post(['DB00515'])), (422, 'TOO_FEW_DRUGS'))
        self.assertEqual(self.code(self.post(['DB00515', 'DB00515'])), (422, 'DUPLICATE_DRUG'))
        self.assertEqual(self.code(self.post(['DB00515', 'DB99999'])), (422, 'UNKNOWN_DRUG'))
        self.assertEqual(self.code(self.post(['DB%05d' % i for i in range(11)])), (422, 'TOO_MANY_DRUGS'))
        self.assertEqual(self.code(self.post(['abc', 'DB00515'])), (400, 'INVALID_REQUEST'))
        self.assertEqual(self.code(self.post('{bozuk', raw=True)), (400, 'INVALID_REQUEST'))


class HistoryApiTests(TestCase):
    def test_requires_login(self):
        self.assertEqual(self.client.get('/api/history/').status_code, 403)

    def test_per_user_history(self):
        a, b = User.objects.create_user('a', password='x'), User.objects.create_user('b', password='x')
        self.client.force_login(a)
        r = self.client.post('/api/history/', {'pairs': [], 'names': {}}, content_type='application/json')
        self.assertEqual(r.status_code, 201)
        item_id = r.json()['id']
        self.assertEqual(self.client.post('/api/history/', {'x': 1}, content_type='application/json').status_code, 400)
        self.assertEqual(len(self.client.get('/api/history/').json()['results']), 1)
        self.client.force_login(b)
        self.assertEqual(self.client.get('/api/history/').json()['results'], [])
        self.assertEqual(self.client.delete(f'/api/history/{item_id}/').status_code, 404)
        self.client.force_login(a)
        self.assertEqual(self.client.delete(f'/api/history/{item_id}/').status_code, 204)
