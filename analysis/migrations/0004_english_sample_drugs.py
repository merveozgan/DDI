from django.db import migrations

DRUGS = [
    ('DB00515', 'Cisplatin', 'Platinum-based antineoplastic', 'Chemotherapy'),
    ('DB00958', 'Carboplatin', 'Platinum-based antineoplastic', 'Chemotherapy'),
    ('DB00531', 'Cyclophosphamide', 'Alkylating agent', 'Chemotherapy'),
    ('DB00997', 'Doxorubicin', 'Anthracycline', 'Chemotherapy'),
    ('DB01229', 'Paclitaxel', 'Taxane', 'Chemotherapy'),
    ('DB01248', 'Docetaxel', 'Taxane', 'Chemotherapy'),
    ('DB00563', 'Methotrexate', 'Antimetabolite', 'Chemotherapy'),
    ('DB00544', 'Fluorouracil', 'Antimetabolite', 'Chemotherapy'),
    ('DB00441', 'Gemcitabine', 'Antimetabolite', 'Chemotherapy'),
    ('DB00904', 'Ondansetron', '5-HT3 receptor antagonist', 'Prevention of nausea and vomiting (supportive)'),
]


def load(apps, schema_editor):
    Drug = apps.get_model('analysis', 'Drug')
    for drug_id, name, drug_class, usage in DRUGS:
        Drug.objects.update_or_create(drug_id=drug_id, defaults={
            'name': name, 'active_ingredient': name, 'drug_class': drug_class, 'usage': usage})


class Migration(migrations.Migration):
    dependencies = [('analysis', '0003_analysis')]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
