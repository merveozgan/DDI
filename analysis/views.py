from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import sumgnn_client
from .models import Analysis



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

    if status != 200:
        return Response(result, status=status)

    if (
        not isinstance(result, dict)
        or not isinstance(result.get('pairs'), list)
        or not result.get('pairs')
        or not isinstance(result.get('model_version'), str)
        or not result.get('model_version')
        or result.get('model_version') == 'mock'
    ):
        return err(
            'INVALID_MODEL_RESPONSE',
            'The model returned an invalid result.',
            502
        )

    from django.utils import timezone
    from django.db import DatabaseError
    import logging

    result = dict(result)

    result.pop('history_id', None)
    result['history_saved'] = False

    names = {}

    for pair in result['pairs']:
        if not isinstance(pair, dict):
            return err(
                'INVALID_MODEL_RESPONSE',
                'Invalid pair result.',
                502
            )

        for side in ('a', 'b'):
            drug_id = pair.get('drug_' + side)
            name = pair.get('drug_' + side + '_name')

            if drug_id:
                names[drug_id] = name or drug_id

    result['names'] = names
    result['t'] = int(
        timezone.now().timestamp() * 1000
    )

    if request.user.is_authenticated:
        try:
            stored_result = dict(result)
            stored_result['history_saved'] = True

            item = Analysis.objects.create(
                user=request.user,
                result=stored_result
            )

            result['history_saved'] = True
            result['history_id'] = item.pk

        except DatabaseError:
            logging.getLogger(__name__).exception(
                'Analysis history could not be saved'
            )

    return Response(result, status=status)


@api_view(['GET'])
def api_model_info(request):
    result, status = sumgnn_client.get_model_info()

    return Response(result, status=status)


def err(code, message, status, details=None):
    error = {'code': code, 'message': message}
    if details:
        error['details'] = details
    return Response({'error': error}, status=status)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def history_list(request):
    items = Analysis.objects.filter(
        user=request.user
    ).order_by('-created_at')[:50]

    return Response({
        'results': [
            {
                'id': a.id,
                'created_at': a.created_at.isoformat(),
                'result': a.result
            }
            for a in items
        ]
    })


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def history_delete(request, pk):
    deleted, _ = Analysis.objects.filter(user=request.user, pk=pk).delete()
    return Response(status=204) if deleted else err('NOT_FOUND', 'Analysis not found.', 404)



@api_view(['GET'])
def drug_get(request, drug_id):

    result, status = sumgnn_client.search_drugs(drug_id)

    if status != 200:
        return Response(result, status=status)

    for item in result.get("results", []):
        if item.get("drug_id") == drug_id:
            return Response(item)

    return err(
        "UNKNOWN_DRUG",
        "Drug not found in the model catalog.",
        404,
        [drug_id]
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_multidrug(request):

    result, status = sumgnn_client.predict_multidrug(
        request.data
    )

    if status != 200:
        return Response(result, status=status)

    if (
        not isinstance(result, dict)
        or result.get("analysis_type") !=
            "joint_graph_with_pairwise_sumgnn_summary"
        or not result.get("model_version")
        or result.get("model_version") == "mock"
        or not isinstance(result.get("biological_graph"), dict)
        or not isinstance(result.get("all_side_effects"), list)
        or not isinstance(result.get("prediction_coverage"), dict)
    ):
        return err(
            "INVALID_MODEL_RESPONSE",
            "Invalid multidrug model response.",
            502
        )

    from django.utils import timezone
    from django.db import DatabaseError
    import logging

    result = dict(result)

    result.pop("history_id", None)
    result["history_saved"] = False

    result["names"] = {
        str(node["id"]).replace("Compound::", ""):
            node.get("name") or node["id"]
        for node in result["biological_graph"]["nodes"]
        if node.get("type") == "drug"
    }

    result["t"] = int(
        timezone.now().timestamp() * 1000
    )

    try:
        stored = dict(result)
        stored["history_saved"] = True

        item = Analysis.objects.create(
            user=request.user,
            result=stored
        )

        result["history_saved"] = True
        result["history_id"] = item.pk

    except DatabaseError:
        logging.getLogger(__name__).exception(
            "Multidrug history could not be saved"
        )

    return Response(result)
