from django.test import TestCase
from django.urls import reverse


class AnalysisTests(TestCase):
    def test_analysis_page_opens(self):
        response = self.client.get(reverse('analysis:analysis'))
        self.assertEqual(response.status_code, 200)

    def test_health_endpoint(self):
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')

class PagesTests(TestCase):
    def test_pages_open(self):
        for url in ['/', '/hakkinda/', '/yardim/', '/ilaclar/', '/ilaclar/DB00515/',
                    '/analiz/', '/sonuclar/', '/gecmis/']:
            self.assertEqual(self.client.get(url).status_code, 200, url)


class DrugApiTests(TestCase):
    def test_health(self):
        self.assertEqual(self.client.get('/api/health/').json()['status'], 'ok')

    def test_list_and_search(self):
        self.assertEqual(len(self.client.get('/api/drugs/').json()['results']), 10)
        r = self.client.get('/api/drugs/?q=cispl').json()['results']
        self.assertEqual([d['drug_id'] for d in r], ['DB00515'])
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
        self.assertIn(data['pairs'][0]['risk_level'], ['high', 'medium', 'low', 'unknown'])

    def test_errors(self):
        self.assertEqual(self.code(self.post(['DB00515'])), (422, 'TOO_FEW_DRUGS'))
        self.assertEqual(self.code(self.post(['DB00515', 'DB00515'])), (422, 'DUPLICATE_DRUG'))
        self.assertEqual(self.code(self.post(['DB00515', 'DB99999'])), (422, 'UNKNOWN_DRUG'))
        self.assertEqual(self.code(self.post(['DB%05d' % i for i in range(11)])), (422, 'TOO_MANY_DRUGS'))
        self.assertEqual(self.code(self.post(['abc', 'DB00515'])), (400, 'INVALID_REQUEST'))
        self.assertEqual(self.code(self.post('{bozuk', raw=True)), (400, 'INVALID_REQUEST'))
