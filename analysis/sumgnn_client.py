import os
import json

from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError


BASE_URL = os.environ.get(
    "SUMGNN_API_URL",
    "http://127.0.0.1:8003"
).rstrip("/")

TIMEOUT = 15


def api_error(code, message, status):
    return {
        "error": {
            "code": code,
            "message": message,
            "details": []
        }
    }, status


def call_api(
    path, method="GET", payload=None, timeout=TIMEOUT
):

    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = Request(
        BASE_URL + path,
        data=data,
        method=method,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )
            return result, response.status

    except HTTPError as exc:
        try:
            result = json.loads(
                exc.read().decode("utf-8")
            )
            return result, exc.code

        except (ValueError, UnicodeError):
            return api_error(
                "ANALYSIS_FAILED",
                "Invalid upstream API response.",
                502
            )

    except (URLError, TimeoutError, OSError):
        return api_error(
            "MODEL_UNAVAILABLE",
            "SumGNN API is currently unavailable.",
            503
        )

    except (ValueError, UnicodeError):
        return api_error(
            "ANALYSIS_FAILED",
            "Invalid upstream API response.",
            502
        )


def search_drugs(query):
    params = urlencode({"q": query})
    return call_api("/api/drugs/?" + params)


def predict_drugs(payload):
    return call_api(
        "/api/predict/",
        method="POST",
        payload=payload
    )


def get_model_health():
    return call_api("/health")


def get_model_info():
    return call_api("/api/model-info/")


def predict_multidrug(payload):
    return call_api(
        "/api/multidrug/",
        method="POST",
        payload=payload,
        timeout=120
    )
