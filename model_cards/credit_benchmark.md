# Model card · Lending Club international credit benchmark

**Status:** International research benchmark only (`CC BY 4.0`, US, 2007–2018).
**Not approved** for live underwriting, Nigerian lending decisions, or replacing
the held SuperLender study.

- **Source:** Zenodo DOI `10.5281/zenodo.11295916` (`LC_loans_granting_model_dataset.csv`, `1,347,681` rows, SHA-256 `207d65b2712f775a91404496ab27c786ac0da6b0f977f849e6d5d8149e925acc`).
- **Task:** Binary granting default prediction (`Default = 1` charged-off/default, `0` fully paid) using strictly application-time inputs (`revenue`, `dti_n`, `loan_amnt`, `fico_n`, `experience_c`, `emp_length`, `purpose`, `home_ownership_n`, plus derived ratios).
- **Evaluation:** Forward chronological split — Train `≤ 2014` (`453,804`), Platt calibration `2015` (`375,543`), Untouched test `2016–2018` (`518,334`).
- **Primary metrics (2016–2018):** Logistic Regression AUC `0.66588` / PR-AUC `0.34953` / KS `0.23574` / Brier `0.16512`; LightGBM AUC `0.66849` / PR-AUC `0.35448` / KS `0.24067` / Brier `0.16451`.
- **Key risks:** Right-censoring in `2018` (`15.75%` vs `23.2%` in `2016–2017`); upward default-rate shift from `2015` (`20.19%`) to `2016–2017` (`23.2%`) causing mild under-prediction (`ECE ~0.035`); missing EAD/LGD; non-transferability outside the US market.
- **Full report:** [reports/credit_benchmark.md](../reports/credit_benchmark.md).
