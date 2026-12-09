from django.db import models


class Drug(models.Model):
    """İlaç kaydı. Gerçek veriler K2'nin hazırladığı tablodan yüklenecek."""

    drug_id = models.CharField('DrugBank kimliği', max_length=7, unique=True)
    name = models.CharField('Ad', max_length=200)
    active_ingredient = models.CharField('Etken madde', max_length=200, blank=True)
    drug_class = models.CharField('İlaç sınıfı', max_length=200, blank=True)
    usage = models.CharField('Kullanım alanı', max_length=300, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.drug_id})'


class Analysis(models.Model):
    """Bir kullanıcının kaydedilmiş analiz sonucu."""

    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='analyses')
    created_at = models.DateTimeField(auto_now_add=True)
    result = models.JSONField()

    class Meta:
        ordering = ['-created_at']
