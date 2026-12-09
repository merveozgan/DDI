from django.db import migrations

# Örnek ilaçlar (gerçek veri gelene kadar). Bilgiler doğrulanmış bir kaynaktan alınmamıştır.
DRUGS = [
    ('DB00515', 'Cisplatin', 'Platin bazlı antineoplastik', 'Kemoterapi'),
    ('DB00958', 'Carboplatin', 'Platin bazlı antineoplastik', 'Kemoterapi'),
    ('DB00531', 'Cyclophosphamide', 'Alkilleyici ajan', 'Kemoterapi'),
    ('DB00997', 'Doxorubicin', 'Antrasiklin', 'Kemoterapi'),
    ('DB01229', 'Paclitaxel', 'Taksan', 'Kemoterapi'),
    ('DB01248', 'Docetaxel', 'Taksan', 'Kemoterapi'),
    ('DB00563', 'Methotrexate', 'Antimetabolit', 'Kemoterapi'),
    ('DB00544', 'Fluorouracil', 'Antimetabolit', 'Kemoterapi'),
    ('DB00441', 'Gemcitabine', 'Antimetabolit', 'Kemoterapi'),
    ('DB00904', 'Ondansetron', '5-HT3 reseptör antagonisti', 'Bulantı ve kusmanın önlenmesi (destekleyici)'),
]


def load(apps, schema_editor):
    Drug = apps.get_model('analysis', 'Drug')
    for drug_id, name, drug_class, usage in DRUGS:
        Drug.objects.update_or_create(drug_id=drug_id, defaults={
            'name': name, 'active_ingredient': name, 'drug_class': drug_class, 'usage': usage})


class Migration(migrations.Migration):
    dependencies = [('analysis', '0001_initial')]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
