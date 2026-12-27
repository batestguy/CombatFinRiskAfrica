from decimal import Decimal

import pytest

from scripts.stress_demo import SCENARIOS, changes_from_baseline, main


def test_assumptions_use_three_fixed_scenarios():
    assert [scenario.name for scenario in SCENARIOS] == ["Baseline", "Moderate", "Severe"]


@pytest.mark.parametrize(
    ("scenario", "gdp", "npl", "gdp_change", "npl_change"),
    [
        (SCENARIOS[0], "3.0", "5.0", "0.0", "0.0"),
        (SCENARIOS[1], "1.0", "7.0", "-2.0", "2.0"),
        (SCENARIOS[2], "-2.0", "10.0", "-5.0", "5.0"),
    ],
)
def test_scenario_levels_and_changes_reconcile(scenario, gdp, npl, gdp_change, npl_change):
    assert scenario.real_gdp_growth_pct == Decimal(gdp)
    assert scenario.npl_ratio_pct == Decimal(npl)
    assert changes_from_baseline(scenario) == (Decimal(gdp_change), Decimal(npl_change))


def test_output_labels_scenarios_and_units(capsys):
    main()

    output = capsys.readouterr().out
    assert "Fictional one-year scenarios. Expected loss unavailable." in output
    assert "Real GDP growth (%)" in output
    assert "NPL ratio (% of gross loans)" in output
    assert "| Severe | -2.0 | 10.0 | -5.0 | +5.0 |" in output
