# Cancer DDI Prediction

AI-Based Prediction of Drug-Drug Interactions
in Cancer Treatment Using Knowledge Graphs.

## Project Overview

This research prototype integrates a trained SumGNN
multi-label prediction model, a FastAPI inference service,
a DRKG-based explanation component and a Django web interface.

## Architecture

Browser -> Django (8000) -> FastAPI (8003)

FastAPI combines:

- Clean SumGNN prediction engine
- Drug identity mapping
- Indexed drug pair lookup
- Post-hoc DRKG biological associations

DRKG explanations are not inputs to the trained model.

## Final Model

- Model: CancerDDI_Clean_20_epoch_dropout_fixed
- Device: CPU
- Training seed: 42
- Training epochs: 20
- Selected checkpoint: Epoch 3
- Selection metric: Validation Micro PR-AUC
- Model-supported drugs: 286
- API-accessible drugs: 283
- Indexed drug pairs: 2443
- Side effect labels: 100
- Training pairs: 1732
- Validation pairs: 353
- Test pairs: 358

## Test Performance

| Metric | Logistic Regression | Previous SumGNN | Final SumGNN |
|---|---:|---:|---:|
| Micro F1 | 0.713078 | 0.742017 | 0.745978 |
| Macro F1 | 0.694247 | 0.721415 | 0.726057 |
| Micro PR-AUC | 0.766905 | 0.813294 | 0.827176 |
| Macro PR-AUC | 0.746758 | 0.791406 | 0.806899 |
| Macro ROC-AUC | 0.758394 | 0.796118 | 0.798358 |

The previous SumGNN result is historical.
Its training graph contained identified held-out pair edges.

The final training graph excludes these held-out pair edges.
The final audit verified 2443 runtime subgraphs.

- Removed graph rows: 290
- Remaining target edges: 0
- Remaining identified held-out edges: 0

The original training seed was not confirmed.
Performance differences cannot be attributed solely
to graph cleaning. Statistical significance has not
been established.

## Installation

The Django application and SumGNN model service
require separate Python environments.

The model service uses the legacy Python 3.8.10
runtime documented in its delivery package.

For Django, use a Python version compatible with
the repository requirements.txt.

### Django Environment

    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe manage.py migrate
    .venv\Scripts\python.exe manage.py check

### Start the Final Model Service

From the extracted final model delivery directory,
using its configured Python 3.8 environment:

    python -m uvicorn api.main:app --app-dir .\SumGNN --host 127.0.0.1 --port 8003

Keep the model service running.

### Start Django

From the Django repository in PowerShell:

    $env:SUMGNN_API_URL = "http://127.0.0.1:8003"
    .venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload

Open:

http://127.0.0.1:8000/

### Verify Model Connection

    Invoke-RestMethod http://127.0.0.1:8000/api/model-info/

Expected model version:

    CancerDDI_Clean_20_epoch_dropout_fixed

## API

- GET /api/health/
- GET /api/model-info/
- GET /api/drugs/?q=mercap
- POST /api/predict/

See API_IMPLEMENTATION_V02.md for the implemented
runtime behavior.

API_SPEC.md preserves the original team draft.
Final contract approval remains a team decision.

## Prediction Behavior

- Supports 2-10 distinct DrugBank identifiers.
- Evaluates unordered pairwise combinations.
- Returns 100 side effect scores for supported pairs.
- Scores are uncalibrated model outputs.
- Clinical probability remains null.
- Clinical risk remains unknown.
- Unsupported pairs return no_data.

DRKG explanation availability is independent
of model prediction availability.

## Delivery

The Django source code is maintained separately
from the model checkpoint, LMDB cache and datasets.

The final model package must contain matching
checkpoint, training graph and subgraph cache files.

The K2 prediction delivery contains 2443 drug pairs
and 244300 side effect scores.

## Verification Status

- Final model evaluation: PASS
- Identified held-out edge audit: PASS
- Final API acceptance: PASS
- K2 prediction export: PASS
- K2 ZIP integrity: PASS
- Django final model connection: PASS
- Final browser prediction: User confirmed

## Limitations

- DrugBank mappings remain provisional.
- Three model-supported drugs lack DrugBank mappings.
- 191 indexed pairs lack complete DrugBank mapping.
- DRKG biological coverage is limited.
- Predictions are restricted to indexed drug pairs.
- Higher-order interactions are not modeled.
- Scores are not calibrated clinical probabilities.
- No clinical risk thresholds have been established.
- Missing predictions do not imply safety.
- DRKG associations do not establish clinical causality.
- The graph audit does not exclude every possible
  leakage mechanism.
- Independent clean-machine installation is unverified.
- Data and model redistribution permissions are pending.
- Final team merge and contract approval are pending.

Research use only. Clinical validation has not been performed.


## K3 Interface Integration

The updated Django interface includes:

- Sidebar navigation and dashboard
- User registration and authentication
- Account-specific analysis history
- Drug detail pages
- Analysis history deletion

Prediction requests are forwarded to the real
SumGNN FastAPI service on port 8003.

The MockPredictor is not used by the integrated
prediction endpoint.

The Django Drug table is not the authoritative
model drug catalog.

### Additional API endpoints

- GET /api/drugs/<drug_id>/
- GET /api/history/
- POST /api/history/
- DELETE /api/history/<id>/

Analysis, results and history pages require login.

The integrated interface requires runtime testing.
Database migrations, authentication, history and
frontend acceptance tests are pending.

## Final SumGNN Integration

- Model: K2_Conservative_20Epoch_Seed42
- Dataset: TWOSIDES and DRKG
- Supported drugs: 283
- Indexed pairs: 2443
- Side effect labels: 100
- Input: 2-10 distinct drugs
- Micro AUPRC: 0.813839
- Macro AUPRC: 0.793476
- Macro AUROC: 0.792826
- Micro F1: 0.739595
- Macro F1: 0.715835
- Django tests: 19/19 PASS
- Delivery package test: PASS

### Multi-drug API

POST /api/multidrug/

Overall score is the mean of successful pair maximum scores.

LOW: below 0.40
MEDIUM: 0.40 to below 0.70
HIGH: 0.70 to 1.00
NO DATA: prediction unavailable.

### Installation

Model Python: 3.8.10
PyTorch: 1.7.1
DGL: 0.6.1
HTTPX: 0.27.2

Use the supplied requirements.lock.txt.
Restore LMDB according to MANIFEST.json.

From K2_Training/SumGNN_K2:

    python -m uvicorn api.multidrug_api:app --host 127.0.0.1 --port 8003

From DDI using its separate Python environment:

    python manage.py migrate
    python manage.py runserver 127.0.0.1:8000

Set DGLBACKEND=pytorch for the model.
Set SUMGNN_API_URL=http://127.0.0.1:8003 for Django.

### Limitations

Scores are not clinical probabilities.
Multi-drug analysis aggregates pairwise predictions.
Missing predictions do not indicate safety.
Graph associations do not establish clinical causality.
Fresh dependency installation remains unverified.
Research and educational use only.
