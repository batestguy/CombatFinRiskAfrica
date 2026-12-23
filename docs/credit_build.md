# Credit data build and training hold

This build reconstructs the July 2017 SuperLender timing audit. It accepts
one application per customer in this snapshot, matching the original
audit. History can contain many loans per customer. A later cohort with
multiple applications per customer needs a new input contract and replay
check. Keep customer and loan keys separate from Xente.

## Reproduce locally

From the repository root use a separate Python 3.12 environment. Install
the pinned packages with `python -m pip install -r requirements-credit.txt`.
Keep the permitted original SuperLender competition archive at the root.
Run `make features` or, on Windows without Make, `python -m scripts.credit_features`.
Run `python -m pytest -q tests/test_credit_features.py` in that environment.
The synthetic tests work without the archive. Use only a successful build.
A failed run may leave files from different runs. Rebuild before use.

The loader projects three fields from each source and rejects incomplete
records and repeated loan keys. It writes private Parquet extracts and an
archive fingerprint under data/private/credit. The raw views read those
extracts. The silver views type dates without inventing a timezone. The
gold table keeps one row per application. The build checks both missing
and unexpected keys. See the [field definitions](data_dictionary.md).

## Decision

The [timing audit](../reports/split_feasibility.md) found too little follow-up
to establish a representative training set. All 335 loans estimated due
by the last application had 15-day terms. A due date cannot establish when
a label became known. No repayment model was fitted, calibrated or approved.
Do not use these features to score people. Reconsider training only with
dated outcomes and adequate follow-up across terms. Recheck availability,
borrower overlap and outcome coverage before a chronological evaluation.
