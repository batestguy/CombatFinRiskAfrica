# CombatFinRiskAfrica

**An End-to-End Credit Risk and Fraud Decisioning Platform for African Fintech**

How many flagged payments can a small review team investigate each day? This project will compare simple rules and statistical models at the same review capacity. A separate lending study examines whether repayment outcomes were available in time to test predictions fairly.

## Current status · Phase 0

The first [January fraud comparison](reports/xente_ranking.md) is complete. The review workspace and Risk Intelligence Copilot remain planned.

| Study | Evidence | Decision |
|---|---|---|
| SuperLender repeat loans | Only 335 of 4,368 loans were estimated due before the last application. All 335 had 15-day terms. Nigerian origin is inferred. | Hold training pending longer dated cohorts and reliable outcome timestamps. |
| Xente payments in Uganda | At 10 daily reviews, logistic regression found 23 of 29 January flags across 210 reviews. The one-hour rule found zero. | Exploratory only. Just 17 customers had flags, and actual reporting delays are unknown. |

The studies keep identities separate. Late settlement does not establish default. Fraud confirmation dates are unavailable.

## Run the tests

From the repository root in a clean Python 3.14 virtual environment, run

```sh
python -m pip install -r requirements.txt
python -m pytest -q -p no:cacheprovider
```

Tests use synthetic fixtures and require no private archives or paid services.

## Reproduce the private audits

Obtain authorized access to [SuperLender](https://zindi.world/competitions/data-science-nigeria-challenge-1-loan-default-prediction/data) and [Xente](https://zindi.world/competitions/xente-fraud-detection-challenge/data). Keep one original ZIP for each study in the repository root with its original filename. Keep archives and extracted records out of version control.

```sh
python scripts/inspect_zindi.py
python scripts/split_feasibility.py
python scripts/xente_quality.py
```

The first script prints aggregate checks. The others regenerate the [timing assessment](reports/split_feasibility.md) and [payment quality report](reports/xente_quality.md). See the [data dictionary](docs/data_dictionary.md) for feature definitions.

## Reproduce the January comparison

Use a separate Python 3.12 environment and the authorized Xente archive.

```sh
python -m pip install -r requirements-ranking.txt
python scripts/xente_ranking.py
```

The script regenerates two local aggregate CSVs. The Markdown report summarizes the results. Keep private inputs and generated tables out of version control.

## Next milestone

Compare LightGBM against the existing methods and a proposed amount-only rule at 5, 10 and 20 daily slots. See the [research findings and proposed experiment](docs/fraud_methods.md). Preserve February 6–12, 2019 for final evaluation.

[Master project plan](Naija%20Fintech%20Project.txt) · [Contributor guide](AGENTS.md)
