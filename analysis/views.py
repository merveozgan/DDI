import logging
import re

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ParseError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Analysis, Drug
from .predictor import ModelUnavailable, get_predictor

logger = logging.getLogger(__name__)
ID_RE = re.compile(r'^DB\d{5}$')
NOTE = 'Results are derived from pairwise interactions; the combined effect of three or more drugs is not modeled.'


# --- Sayfalar ---
def drugs(request):
    return render(request, 'analysis/drugs.html')


def drug_detail(request, drug_id):
    return render(request, 'analysis/drug_detail.html', {'drug_id': drug_id})


@login_required
def analysis_page(request):
    return render(request, 'analysis/analysis.html')


@login_required
def results(request):
    return render(request, 'analysis/results.html')


@login_required
def history(request):
    return render(request, 'analysis/history.html')


# --- API (API_SPEC.md) ---
def err(code, message, status, details=None):
    error = {'code': code, 'message': message}
    if details:
        error['details'] = details
    return Response({'error': error}, status=status)


def drug_dict(d):
    return {'drug_id': d.drug_id, 'name': d.name, 'active_ingredient': d.active_ingredient,
            'drug_class': d.drug_class, 'usage': d.usage}


@api_view(['GET'])
def health(request):
    """Sunucu ve REST Framework ayarlarının çalıştığını doğrular."""
    return Response({'status': 'ok', 'api_version': 'v0.1'})


@api_view(['GET'])
def drug_list(request):
    q = request.query_params.get('q', '').strip()
    qs = Drug.objects.all()
    limit = 200
    if q:
        if len(q) < 2:
            return err('INVALID_REQUEST', 'q en az 2 karakter olmalıdır.', 400)
        qs = qs.filter(Q(name__icontains=q) | Q(active_ingredient__icontains=q) | Q(drug_id__icontains=q))
        limit = 20
    return Response({'results': [drug_dict(d) for d in qs[:limit]]})


@api_view(['GET'])
def drug_get(request, drug_id):
    drug = Drug.objects.filter(drug_id=drug_id).first()
    if not drug:
        return err('UNKNOWN_DRUG', 'İlaç bulunamadı.', 404, [drug_id])
    return Response(drug_dict(drug))


@api_view(['POST'])
def predict(request):
    try:
        data = request.data
    except ParseError:
        return err('INVALID_REQUEST', 'Geçersiz JSON.', 400)
    ids = data.get('drugs') if isinstance(data, dict) else None
    if not isinstance(ids, list) or not all(isinstance(i, str) and ID_RE.match(i) for i in ids):
        return err('INVALID_REQUEST', '"drugs" alanı DrugBank kimliklerinden (DB00000) oluşan bir liste olmalıdır.', 400)
    if len(ids) < 2:
        return err('TOO_FEW_DRUGS', 'En az 2 ilaç gönderilmelidir.', 422)
    if len(ids) > settings.MAX_DRUGS:
        return err('TOO_MANY_DRUGS', f'En fazla {settings.MAX_DRUGS} ilaç gönderilebilir.', 422)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        return err('DUPLICATE_DRUG', 'Aynı ilaç birden fazla kez gönderilmiş.', 422, dup)
    names = dict(Drug.objects.filter(drug_id__in=ids).values_list('drug_id', 'name'))
    unknown = [i for i in ids if i not in names]
    if unknown:
        return err('UNKNOWN_DRUG', 'Bir veya daha fazla ilaç bulunamadı.', 422, unknown)
    try:
        predictor = get_predictor()
        pairs = predictor.predict(ids, names)
    except ModelUnavailable:
        return err('MODEL_UNAVAILABLE', 'Model şu anda hazır değil.', 503)
    except Exception:
        logger.exception('Tahmin sırasında hata')
        return err('ANALYSIS_FAILED', 'Analiz tamamlanamadı.', 500)
    return Response({'api_version': 'v0.1', 'model_version': predictor.model_version,
                     'graph_version': predictor.graph_version, 'note': NOTE, 'pairs': pairs})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def history_list(request):
    if request.method == 'POST':
        data = request.data
        if not isinstance(data, dict) or not isinstance(data.get('pairs'), list):
            return err('INVALID_REQUEST', 'Result must contain a "pairs" list.', 400)
        item = Analysis.objects.create(user=request.user, result=data)
        return Response({'id': item.id}, status=201)
    items = Analysis.objects.filter(user=request.user)[:50]
    return Response({'results': [{'id': a.id, 'created_at': a.created_at.isoformat(), 'result': a.result} for a in items]})


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def history_delete(request, pk):
    deleted, _ = Analysis.objects.filter(user=request.user, pk=pk).delete()
    return Response(status=204) if deleted else err('NOT_FOUND', 'Analysis not found.', 404)
