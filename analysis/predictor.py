from django.conf import settings
from django.utils.module_loading import import_string


class ModelUnavailable(Exception):
    """Model yüklenemediğinde veya hazır olmadığında fırlatılır (API: 503)."""


class MockPredictor:
    """Geçici tahmin edici: sonuçlar temsilidir, gerçek model çıktısı değildir.

    K1'in modeli bu arayüzü uygulamalı:
        predict(drug_ids, names) -> API_SPEC.md 3.2'deki "pairs" listesi
    Sonra settings.py içindeki PREDICTOR değeri modelin sınıf yoluna çevrilir.
    """

    model_version = 'mock'
    graph_version = 'mock'

    def predict(self, drug_ids, names):
        pairs = []
        for i, a in enumerate(drug_ids):
            for b in drug_ids[i + 1:]:
                h = sum(ord(c) for c in a + b)
                no_data = h % 7 == 0
                path = [] if no_data or h % 5 == 0 else [{
                    'path': [
                        {'id': a, 'type': 'drug', 'name': names[a]},
                        {'id': 'SAMPLE', 'type': 'target', 'name': 'Sample target'},
                        {'id': b, 'type': 'drug', 'name': names[b]},
                    ],
                    'relations': ['sample', 'sample'],
                    'source': 'Sample data',
                }]
                pairs.append({
                    'drug_a': a, 'drug_b': b,
                    'status': 'no_data' if no_data else 'ok',
                    'probability': None if no_data else round(0.55 + (h % 40) / 100, 2),
                    'risk_level': 'unknown' if no_data else ['high', 'medium', 'low'][h % 3],
                    'explanation': path,
                    'explanation_status': 'found' if path else 'not_found',
                })
        return pairs


def get_predictor():
    return import_string(settings.PREDICTOR)()
