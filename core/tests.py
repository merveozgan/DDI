from django.contrib.auth.models import User
from django.test import TestCase


class AccountTests(TestCase):
    def test_public_pages(self):
        for url in ['/', '/about/', '/accounts/login/', '/accounts/register/']:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertContains(self.client.get('/'), 'DDI Platform')

    def test_register_logs_in(self):
        r = self.client.post('/accounts/register/', {'username': 'meral', 'password1': 'Guclu-Sifre-2026', 'password2': 'Guclu-Sifre-2026'})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects.filter(username='meral').exists())
        self.assertEqual(self.client.get('/history/').status_code, 200)
