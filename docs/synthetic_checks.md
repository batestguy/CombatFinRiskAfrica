# Reproduce the fictional payment checks

Run these commands from the repository root. They use fictional payments
and require no credentials or data archives. The two environments have
different NumPy and pandas versions. Keep them separate. Package downloads
may require internet access. Direct requirements are pinned, but indirect
dependencies can change.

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
