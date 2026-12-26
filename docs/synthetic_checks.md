# Reproduce the fictional payment checks

Run these commands from the repository root. They use fictional payments
and require no credentials or data archives. The two environments have
different NumPy and pandas versions. Keep them separate. Package downloads
may require internet access. Direct requirements are pinned, but indirect
dependencies can change.

## Clean checkout verification

On 26 December 2026, a fresh local clone of `b755845` passed both demo
replays and all 45 targeted tests. From the repository root, run the
first two commands with the service dependencies installed. The third
uses the separate training environment. Run the [drift report](../reports/synthetic_monitoring.md#how-to-reproduce)
to inspect the simulated change. Generated files stay local.

```sh
python -B -m scripts.check_demo_replay
python -B -m pytest -q -p no:cacheprovider tests/test_xente_policy.py tests/test_review_service.py
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt --with-requirements requirements-monitoring.txt python -B -m unittest discover -s tests -p "test_*synthetic*.py"
```

Expect 38 policy and service tests and seven monitoring, tracking and
rollback tests. Check for skips if either optional dependency is missing.

## Payment review and policy

Use Python 3.14.4, the version checked on Windows.

```sh
python -B -m scripts.check_synthetic
```

The runner creates a temporary environment, installs binary packages from
[requirements.txt](../requirements.txt), checks dependency compatibility,
runs the policy and service tests, then runs the walkthrough twice in
fresh source folders. It removes the temporary environment on exit.

The December 23, 2026 run passed 38 tests. Both walkthroughs returned
80 points, one waiting case, 1,500 seconds remaining, closure, an unchanged
retry and a matching replay. The final output includes source hashes and
package versions. For a quick replay with the demo packages already
installed, run `python -B -m scripts.check_demo_replay`.

## Feature generation and training

With uv and Python 3.12 available, run this separate check.

```sh
uv run --no-project --isolated --python 3.12 --with-requirements requirements-ranking.txt python -B -m scripts.check_synthetic_training
```

The verified run used Python 3.12.13 and the versions in
[requirements-ranking.txt](../requirements-ranking.txt). The
[fixture definition](data_dictionary.md#fictional-training-check) explains
the time range, key, seed and artificial labels.

| Period in UTC | Payments | Use |
| --- | ---: | --- |
| Dec 19, 2018 – Jan 1, 2019 | 1,344 | Fit logistic regression and LightGBM |
| Jan 2–8, 2019 | 672 | Retain payment history while withholding outcomes |
| Jan 9–15, 2019 | 672 | Score each payment once per model in each run |

The check independently calculates log absolute amount, credit indicator,
hour, weekday and each customer's previous one-hour and 24-hour counts.
It verifies the score range and payment order. Reversing all labels from
January 2 onward left every score unchanged. Changing January 15 amounts
and customer assignments left all earlier features and the first 576
scores per model unchanged.

Both commands return a nonzero exit code on failure. For installation
errors, check the interpreter version and availability of the required
packages. For a mismatch, inspect the failing check before changing any
expected values. Neither command needs the reserved week.

The artificial labels follow a fixed amount rule. These checks establish
software behavior on the fixture only. They provide no estimate of fraud
detection accuracy. No model is saved or registered.

## Run training and monitoring together

From the project root, use the first command to run both fictional checks.
Use the second to verify the last completed pair without fitting again.

```sh
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt --with-requirements requirements-monitoring.txt python -B -m scripts.track_synthetic --workflow
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt --with-requirements requirements-monitoring.txt python -B -m scripts.track_synthetic --workflow --latest
```

The output includes a shared workflow ID and both verified summaries.
The paired workflow saves the original fictional logistic model as
`logistic.json` beside the training summary. It contains the fitted
scaling values, coefficients, intercept, ordered features, seed, training
cutoff, package versions and training run ID. Keep it local. No payment
rows, individual scores or fitted tree are stored in this file.

A fresh Python process loads the numeric values without fitting. Across
January 9–22, 2019 UTC the check compares 1,344 scores with absolute
tolerance 1e-12 and zero relative tolerance. Daily rankings and the ten
selected payments per day must match exactly. Monitoring loads the same
file only after the comparison passes. The standalone monitoring command
still fits its own model.

Both records include the model file hash. A lookup checks the file and
its training identity against the saved record. Keep the original
package versions available. A missing or changed file stops verification.
The hash checks consistency with the local database and assumes that
database is trusted. Earlier pairs without a file remain readable with
`saved_model_verified` set to false. This command does not register or deploy models.

If training fails, monitoring is skipped. If monitoring fails, the
training record remains available. Both failures return a nonzero exit
code. Rerun the first command to create a fresh pair. The second command
ignores standalone runs and incomplete pairs. If a saved summary fails
verification, inspect it before relying on the result.

## Rehearse a local rollback

Run this from the project root. Each invocation creates a separate local
MLflow registry entry for two fictional versions. Keep the rehearsal ID
printed with the result. The payment service never reads this registry.

```sh
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt --with-requirements requirements-monitoring.txt python -B -m scripts.synthetic_rollback
```

1. Version 1 uses the default logistic model. Version 2 uses stronger
   regularization (`C=0.01`) to produce distinct scores for this exercise.
   Each version points to a local numeric file and its training and
   monitoring records. Keep the database and files together.
2. The rehearsal moves the local `active` alias from 1 to 2 and records
   the simulated input alert against version 2. Both versions see the
   same doubled amounts. The alert tests traceability. It cannot establish
   model deterioration and remains after recovery.
3. Before restoring version 1, the check verifies its file, matching
   training and monitoring records and exact reference prediction hash.
   It then reads the active version back and checks all 1,344 scores,
   daily ranks and 140 selected payments. The registry retains both
   versions. Ordinary `--latest` lookups skip rehearsal runs.

### Check or recover a rehearsal

Append `--status ID` to the command above using the printed ID. This
checks the active version without training. If the rehearsal stopped
after switching, append `--restore ID` instead to verify and select
version 1 again. Confirm `active_version` is `1` and `fixture_verified`
is true. Use one writer per rehearsal. The local database is trusted.

If verification fails before the switch, the alias stays unchanged.
Preserve the files and check the original package versions and local
paths. A missing or damaged baseline needs its original verified files.
If no baseline was created, start a new rehearsal. A fresh rehearsal
cannot repair an older one. Check status after any interrupted write.
Never substitute historical or reserved records.

To exercise the failure paths in a temporary database, use the same
command with `scripts.synthetic_rollback` replaced by
`unittest discover -s tests -p test_synthetic_rollback.py`.

## Track training locally

From the repository root, run the first command to train and record a
new fictional run. The second reads the latest successful summary without
training. Both use a separate Python 3.12 environment.

```sh
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt python -B -m scripts.track_synthetic
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt python -B -m scripts.track_synthetic --latest
```

MLflow stores run metadata in `data/synthetic_tracking/runs.db` and a
`summary.json` per run under `data/synthetic_tracking/artifacts/`. Keep
both together at the original location. The database uses absolute local
artifact paths. Git ignores these files. No server or account is required.

The summary records the seed, scoring period start, training cutoff,
model settings, package versions, source hashes, row counts and timing
checks. A value of 1 means a check passed. The runner compares the saved
summary with the database and verifies its file hash. Failed runs are
excluded from the latest successful result. If verification fails, preserve
the affected files for inspection. A new run creates a separate record.

The standalone training command stores no payment rows, fitted models
or individual predictions. Paired runs also save the logistic model.
The separate service checks above remain independent.

To test failure handling and detection of changed summaries in a temporary
database, run the following command.

```sh
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt python -B -m unittest discover -s tests -p test_synthetic_tracking.py
```

## Track monitoring locally

Use both dependency lists to run the [fictional rehearsal](../reports/synthetic_monitoring.md)
and save a new result. The second command verifies the latest successful
monitoring result without rerunning the simulation. The third tests both
experiments in temporary storage.

```sh
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt --with-requirements requirements-monitoring.txt python -B -m scripts.track_synthetic --monitoring
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt --with-requirements requirements-monitoring.txt python -B -m scripts.track_synthetic --monitoring --latest
uv run --no-project --isolated --python 3.12 --with-requirements requirements-tracking.txt --with-requirements requirements-monitoring.txt python -B -m unittest discover -s tests -p test_synthetic_tracking.py
```

The local database keeps `fictional-payment-monitoring` separate from
training. Each run saves its own aggregate summary. It leaves the standalone
HTML report and JSON file untouched. Compare `reference` (January 9–15)
with `current` (January 16–22, 2019 UTC). Median amounts are in UGX.
Precision and recall are fractions based on available outcomes only.
The two drift distances use all payments. These simulated changes provide
no evidence about live fraud detection.
