# K1 V2 Final Delivery

Model: K1_Expanded_362_20Epoch_Seed42

## Improvements

- 76 additional chemotherapy drugs
- 362 model drugs
- 359 API-accessible drugs
- 7641 indexed drug pairs
- 100 MedDRA side-effect labels
- 586734 biological graph edges
- 7433 graph nodes
- Updated biological entity names
- Dynamic pair prediction
- Multi-drug analysis for 2-10 drugs
- Model-based LOW/MEDIUM/HIGH alerts
- Classification threshold: 0.40

## Test results

- Micro AP: 0.818592
- Macro AP: 0.795734
- Macro ROC-AUC: 0.792266
- Micro F1 at threshold 0.50: 0.729335
- Dynamic test coverage: 852/1137
- Django tests: 19/19 passed

## Installation

Extract K1_V2_Final_Delivery.zip.
Follow the README inside the package.
Restore the LMDB runtime asset.

API port: 8004
Django port: 8000

Set SUMGNN_API_URL to http://127.0.0.1:8004

## Limitations

Research prototype only.
Model scores are not clinical probabilities.
Clinical risk is not assessed.
Higher-order interactions are not directly learned.
DrugBank mappings are provisional.
Biological associations do not establish causality.
Fresh-environment installation remains unverified.
