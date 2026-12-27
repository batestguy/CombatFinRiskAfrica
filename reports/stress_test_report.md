# Phase 3, Stage 4 stress scenarios

The three scenarios show how a fictional one-year downturn could put pressure on
loan repayments. The GDP growth rates and nonperforming loan ratios are chosen
for the exercise. The calculation measures the change from the fictional
baseline. Credit model training and expected-loss estimation remain blocked.

## Scenario assumptions and changes

Real GDP growth is the percentage change in inflation-adjusted output over the
year. The nonperforming loan (NPL) ratio is the balance of nonperforming loans
divided by the gross loan balance at year-end. Each change is the scenario rate
minus the baseline rate, expressed in percentage points (pp).

| Scenario | Real GDP growth (%) | NPL ratio (% of gross loans) | GDP change (pp) | NPL change (pp) |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 3.0 | 5.0 | 0.0 | 0.0 |
| Moderate | 1.0 | 7.0 | −2.0 | +2.0 |
| Severe | −2.0 | 10.0 | −5.0 | +5.0 |

The baseline provides a reference with output growing and 5.0% of gross loan
balances classed as nonperforming. In the moderate scenario, slower growth
could reduce business sales and household earnings. Borrowers with less cash
after expenses could be more likely to pay late. In the severe scenario, falling
output could put more pressure on income and cash reserves. Missed instalments
could become more frequent or take longer to catch up.

Both shocks set the GDP and NPL figures independently of any fitted model. The
NPL ratio can also change when gross lending, cures or write-offs change. Its
increase therefore gives no quantitative estimate of a borrower's chance of
missing a payment or defaulting.

## Expected-loss feasibility

A one-year portfolio loss estimate would require probability of default,
exposure at default and loss given default over a consistent horizon. It would
also require validated links between macro scenarios and portfolio outcomes.
The SuperLender study covers repeat-loan lateness. The documented follow-up is
too short for credible forward validation, and a late instalment alone cannot
establish default. The project also lacks verified exposure at default, net
recoveries and scenario effects for this portfolio. The one-year scenario
cannot fill those gaps for the shorter loan terms. The Xente study concerns
Ugandan payment fraud and supplies no credit-loss evidence. See the
[split feasibility audit](split_feasibility.md).

Revisiting the loss question would require longer cohorts with dated defaults,
exposures and recoveries, and aligned macro histories with enough observations
to test the scenario assumptions against later outcomes. For this stage, the
numeric results are limited to the hypothetical percentage-point changes above.

## Reproduce the scenario arithmetic

Run from the project root. The script uses the Python standard library and
reads no records. The tests reconcile both changes against independently
specified results for all three scenarios.

```text
python -m scripts.stress_demo
python -m pytest -q -p no:cacheprovider tests/test_stress_demo.py
```

The script printed all three scenarios with their expected deltas. Five tests
and the repository's Ruff lint checks passed locally.
