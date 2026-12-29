# International credit scoring benchmark · Lending Club (CC BY 4.0)

**29 December 2026 · Verified out-of-time benchmark (US peer-to-peer loans, 2007–2018).**

This international benchmark validates a full, leakage-safe credit scoring pipeline
(chronological split, train-only preprocessing, Platt calibration, decile lift,
right-censoring analysis, and subgroup checks) while **SuperLender (inferred Nigeria)**
remains **ON HOLD** pending dated multi-term outcomes. **US Lending Club scores do
not transfer to Nigerian borrowers.**

## Provenance & reproducibility

- **Dataset:** *Lending Club loan dataset for granting models* ([Zenodo 10.5281/zenodo.11295916](https://doi.org/10.5281/zenodo.11295916))
- **Licence:** CC BY 4.0 (Universidad Complutense de Madrid curation)
- **Access date:** 29 December 2026
- **File:** `LC_loans_granting_model_dataset.csv` (`167,468,415` bytes, kept gitignored under `data/private/credit_benchmark/`)
- **SHA-256:** `207d65b2712f775a91404496ab27c786ac0da6b0f977f849e6d5d8149e925acc`
- **Rows:** `1,347,681` loans (`2007–2018`)
- **Command:** `C:\Users\TOSHIBA\ds-general\python.exe scripts/credit_benchmark.py` (Python `3.12.13`, `scikit-learn 1.9.0`, `lightgbm 4.7.0`, `pandas 2.2.3`)

## Strict chronological split

| Partition | Issue years | Loans | Defaults | Default rate |
|---|---|---:|---:|---:|
| Training (all fitting) | ≤ 2014 | 453,804 | 77,260 | 17.02% |
| Calibration (Platt scaling) | 2015 | 375,543 | 75,802 | 20.19% |
| Untouched out-of-time test | 2016–2018 | 518,334 | 116,187 | 22.42% |

All imputers, scalers, and encoders were fitted on **≤ 2014 training data only**.
Features use strictly application-time granting fields (`revenue`, `dti_n`,
`loan_amnt`, `fico_n`, `experience_c`, `emp_length`, `purpose`,
`home_ownership_n`, plus derived `log_revenue`, `log_loan_amnt`, and
`loan_to_income`). Free text (`title`, `desc`), IDs, and geographic proxies
(`zip_code`, `addr_state`) are excluded.

## Out-of-time test results (2016–2018 · n = 518,334)

| Model | ROC-AUC (95% CI*) | PR-AUC | KS | Brier (raw → cal) | 10-bin ECE |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.66588 (0.66084–0.67146) | 0.34953 | 0.23574 | 0.16737 → 0.16512 | 0.03569 |
| LightGBM (200 trees, 31 leaves) | 0.66849 (0.66348–0.67399) | 0.35448 | 0.24067 | 0.16678 → 0.16451 | 0.03528 |

*\*500 bootstrap draws on a deterministic 50,000-row sample (`seed=42`).*

Both models show strong monotonic separation across risk deciles: LightGBM's
lowest-risk decile defaults at **6.66%** (`0.30×` overall) while its highest-risk
decile defaults at **42.66%** (`1.90×` overall — **6.4×** top-to-bottom spread).
Logistic Regression tracks closely (**7.01%** to **42.47%**, **6.1×** spread).

## LightGBM 10-decile out-of-time separation (2016–2018)

| Decile | Loans | Defaults | Actual default rate | Mean predicted | Lift vs overall |
|---:|---:|---:|---:|---:|---:|
| 1 | 51,834 | 3,453 | 6.66% | 5.58% | 0.30× |
| 2 | 51,833 | 5,965 | 11.51% | 9.42% | 0.51× |
| 3 | 51,833 | 7,724 | 14.90% | 11.96% | 0.66× |
| 4 | 51,834 | 9,018 | 17.40% | 14.18% | 0.78× |
| 5 | 51,833 | 10,395 | 20.06% | 16.33% | 0.89× |
| 6 | 51,833 | 11,676 | 22.53% | 18.64% | 1.00× |
| 7 | 51,834 | 13,296 | 25.65% | 21.30% | 1.14× |
| 8 | 51,833 | 15,021 | 28.98% | 24.56% | 1.29× |
| 9 | 51,833 | 17,527 | 33.81% | 29.07% | 1.51× |
| 10 | 51,834 | 22,112 | 42.66% | 37.85% | 1.90× |

## Year-by-year test breakdown & right-censoring warning

| Test year | Loans | Default rate | Logistic AUC | LightGBM AUC | LightGBM ECE |
|---:|---:|---:|---:|---:|---:|
| 2016 | 293,057 | 23.28% | 0.66052 | 0.66264 | 0.03775 |
| 2017 | 169,117 | 23.13% | 0.66977 | 0.67261 | 0.04760 |
| 2018 | 56,160 | 15.75% | 0.66824 | 0.67442 | 0.01473 |

The sharp drop in 2018 observed default rate (`15.75%` vs `~23.2%` in 2016–2017)
reflects **right-censoring**: only loans that closed early (paid off or charged
off before the archive cutoff) enter this granting dataset. Both models also
under-predicted average 2016–2017 default rates after 2015 Platt calibration
because aggregate default risk rose from `20.19%` (2015) to `23.28%` (2016).

## Subgroup summary (LightGBM, 2016–2018)

| Home ownership | Loans | Default rate | Mean predicted | ROC-AUC |
|---|---:|---:|---:|---:|
| MORTGAGE | 255,884 | 18.66% | 17.09% | 0.66813 |
| RENT | 198,787 | 27.16% | 21.22% | 0.65777 |
| OWN | 63,377 | 22.71% | 18.83% | 0.64141 |
| OTHER | 286 | 19.58% | 17.93% | 0.64767 |

## Limitations & non-transferability

- **Geography:** United States peer-to-peer loans (2007–2018). Cannot establish
  credit performance, thresholds, or fairness for Nigerian or Ugandan borrowers.
- **No SuperLender replacement:** SuperLender repeat-loan lateness remains
  **ON HOLD** ([credit_readiness_decision.md](credit_readiness_decision.md)).
- **No expected loss:** Dataset supplies binary `Default`, not exposure at
  default (EAD) or loss given default (LGD).
- **Attribution:** Cite Zenodo DOI `10.5281/zenodo.11295916` (CC BY 4.0) when
  referencing these benchmark aggregates.
