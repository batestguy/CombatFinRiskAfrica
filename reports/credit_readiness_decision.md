# Stage 5 · Credit data readiness decision

**29 December 2026 · Decision — Keep credit scoring ON HOLD.**

The SuperLender July 2017 repeat-loan study does **not** meet the seven
mandatory readiness gates required for credible forward validation. No
credit model has been fitted, calibrated, or scored. Expected-loss
estimation (PD, EAD, LGD) remains blocked.

## Gate audit · SuperLender July 2017

Reproduce the deterministic gate check with:

```text
python -m pytest -q -p no:cacheprovider tests/test_credit_readiness.py
```

All aggregate counts trace directly to [split_feasibility.md](split_feasibility.md).

| Gate | Status | Verified evidence |
|---|---|---|
| 1. Explicit timezone & application times | **Fail** | Source clock timezone is unspecified (`2017-07-01` to `2017-07-30`). |
| 2. Observed outcome timestamps | **Fail** | Only proxy due dates (`approval + term`) exist; actual settlement dates are absent. |
| 3. Mature outcomes across all loan terms | **Fail** | Only 1 of 4 term bands matured (`335/919` 15-day; `0/3,129` 30-day; `0/288` 60-day; `0/32` 90-day). |
| 4. ≥ 3 sequential mature periods | **Fail** | Zero full sequential train / calibrate / test windows mature before final application. |
| 5. Default distinct from lateness (EAD/LGD) | **Fail** | Target records repeat-loan lateness, not default; exposure and recovery data are missing. |
| 6. Post-application leakage masking | **Pass** | Audited `18,183` history rows; masked `756` closure and `664` first-payment timestamps at/after application (counts can overlap; `9` lacked history). |
| 7. Authorized access & verified geography | **Fail** | Local study authorized for private research only (no redistribution); Nigerian origin is inferred, not confirmed by provider. |

## Term coverage at final application

| Term (days) | Loans | Estimated due | Late (due) | On time (due) |
|---:|---:|---:|---:|---:|
| 15 | 919 | 335 | 125 | 210 |
| 30 | 3,129 | 0 | 0 | 0 |
| 60 | 288 | 0 | 0 | 0 |
| 90 | 32 | 0 | 0 | 0 |
| **Total** | **4,368** | **335** | **125** | **210** |

## Entry criteria to lift the hold

To revisit credit modelling, obtain an authorized lending dataset with:

1. Explicit UTC (or documented local) application timestamps.
2. Actual settlement/default outcome dates covering every loan term offered.
3. At least three sequential mature periods for fitting, calibration, and an untouched final test.
4. Clear definition distinguishing late repayment from default (plus exposure and recovery series if loss estimates are requested).
5. Independent review before comparing a logistic/scorecard baseline against tree models.

SuperLender identities remain permanently separate from Ugandan Xente payment records.
