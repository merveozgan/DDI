from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response

from . import sumgnn_client


def drugs(request):
    return render(request, 'analysis/drugs.html')


def drug_detail(request, drug_id):
    return render(
        request,
        'analysis/drug_detail.html',
        {'drug_id': drug_id}
    )


def analysis_page(request):
    return render(request, 'analysis/analysis.html')


def results(request):
    return render(request, 'analysis/results.html')


def history(request):
    return render(request, 'analysis/history.html')


@api_view(['GET'])
def health(request):
    model_health, status = sumgnn_client.get_model_health()

    ready = (
        status == 200
        and model_health.get("model_loaded") is True
    )

    return Response({
        "status": "ok" if ready else "degraded",
        "api_version": "0.2.0",
        "model_available": ready,
        "sumgnn": model_health
    })


@api_view(['GET'])
def api_drugs(request):
    query = request.query_params.get("q", "")

    result, status = sumgnn_client.search_drugs(query)

    return Response(result, status=status)


@api_view(['POST'])
def api_predict(request):
    result, status = sumgnn_client.predict_drugs(
        request.data
    )

    return Response(result, status=status)


@api_view(['GET'])
def api_model_info(request):
    result, status = sumgnn_client.get_model_info()

    return Response(result, status=status)
