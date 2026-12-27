"""Print fictional one-year repayment stress assumptions and their changes."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Scenario:
    name: str
    real_gdp_growth_pct: Decimal
    npl_ratio_pct: Decimal


BASELINE = Scenario("Baseline", Decimal("3.0"), Decimal("5.0"))
SCENARIOS = (
    BASELINE,
    Scenario("Moderate", Decimal("1.0"), Decimal("7.0")),
    Scenario("Severe", Decimal("-2.0"), Decimal("10.0")),
)


def changes_from_baseline(scenario: Scenario) -> tuple[Decimal, Decimal]:
    """Return the GDP growth and NPL ratio changes in percentage points."""
    return (
        scenario.real_gdp_growth_pct - BASELINE.real_gdp_growth_pct,
        scenario.npl_ratio_pct - BASELINE.npl_ratio_pct,
    )


def main() -> None:
    print("Fictional one-year scenarios. Expected loss unavailable.")
    print(
        "| Scenario | Real GDP growth (%) | NPL ratio (% of gross loans) |"
        " GDP change (pp) | NPL change (pp) |"
    )
    print("| --- | ---: | ---: | ---: | ---: |")
    for scenario in SCENARIOS:
        gdp_change, npl_change = changes_from_baseline(scenario)
        print(
            f"| {scenario.name} | {scenario.real_gdp_growth_pct:.1f} |"
            f" {scenario.npl_ratio_pct:.1f} | {gdp_change:+.1f} | {npl_change:+.1f} |"
        )


if __name__ == "__main__":
    main()
