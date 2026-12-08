# API Implementation - Version 0.2.0

## Status

Implemented and locally verified on the
k1-sumgnn-integration branch.

This document describes the current implementation.
It does not constitute final team contract approval.

The original API_SPEC.md is retained for review.

## Services

FastAPI base URL:
http://127.0.0.1:8003

Django base URL:
http://127.0.0.1:8000

## Endpoints

| Method | FastAPI | Django |
|---|---|---|
| GET | /health | /api/health/ |
| GET | /api/model-info/ | /api/model-info/ |
| GET | /api/drugs/ | /api/drugs/ |
| POST | /api/predict/ | /api/predict/ |

FastAPI interactive documentation:

http://127.0.0.1:8003/docs

## Prediction Request

    {
        "drugs": ["DB01033", "DB00656"]
    }

Drug identifiers use DrugBank IDs.

Requests accept 2-10 distinct drugs.

For N drugs, N*(N-1)/2 unordered pairs
are evaluated independently.

## Prediction Fields

| Field | Meaning |
|---|---|
| status | ok, no_data or error |
| probability | null; clinical probability unavailable |
| risk_level | unknown; clinical risk not established |
| max_side_effect_score | Maximum available model score |
| side_effects | Individual MedDRA label predictions |
| explanation | Post-hoc DRKG association information |
| explanation_status | available, partial or unavailable |
| graph_version | Knowledge graph version information |

Each supported pair has 100 side effect scores.

The prediction threshold is 0.5.
This is a binary classification threshold,
not a clinical risk threshold.

## Verified Reference Prediction

Drugs:

- DB01033: Mercaptopurine
- DB00656: Trazodone

Model version:
CancerDDI_Clean_20_epoch_dropout_fixed

Status: ok

| Side effect | Model score |
|---|---:|
| Diarrhoea | 0.825809 |
| Vomiting | 0.768479 |
| Nausea | 0.741065 |
| Fatigue | 0.704296 |
| Pyrexia | 0.664492 |

Maximum model score: 0.825809

Clinical probability: null

Clinical risk: unknown

DRKG explanation status: unavailable

## DRKG Explanation Behavior

Graph version: drkg_local_2b60c63f4726

Supported association categories:

- Shared enzymes
- Shared targets
- Shared carriers
- Shared genes
- Shared pathways
- Shared side effects

Known DDI records are reported separately.

Available, partial and unavailable explanation
states have been verified.

Missing graph coverage is not equivalent
to the absence of biological relationships.

DRKG explanations are post-hoc associations,
not causal explanations of the model output.

## Error Handling

Verified request validation includes:

- TOO_FEW_DRUGS
- DUPLICATE_DRUG
- UNKNOWN_DRUG

Duplicate drug requests return HTTP 422.

Unsupported indexed pairs may return no_data
without invalidating the complete request.

A no_data result does not establish safety.

## Contract Differences

Compared with the original v0.1 draft:

- No calibrated interaction probability is returned.
- No clinical low/medium/high risk is assigned.
- Individual side effect scores are returned.
- Structured DRKG associations replace the draft
  path-only explanation representation.
- Explanation coverage is explicitly represented.

The implemented behavior is locally verified.
Final contract approval remains pending.

The 5-second target for the maximum 45-pair
request has not been formally certified.

Research use only.
