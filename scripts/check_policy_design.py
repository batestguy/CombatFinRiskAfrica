"""Version 1 research design. Validate dates and scenario coverage without accessing data."""
from datetime import date, timedelta
from hashlib import sha256
from itertools import product
from pathlib import Path

PUBLIC_SHA256 = "3bc9eae9898bd49e82f2e3cfa2d4e6d35d65405bb2aee9321396afb74adbd7c0"
WEEK = timedelta(days=7)
END = date(2019, 1, 23)
TESTS = tuple(END - n * WEEK for n in (3, 2, 1))
LAGS = (1, 7, 14)
CAPS = (5, 10, 20)
COSTS = (1, 10, 50, 100)
UNITS = ("payment", "customer_day")
METHODS = ("none", "first", "amount", "activity", "logistic", "tree")
PRIMARY = (7, 10, 10, "payment")
DAILY_ANCHORS = (1, 2, 3, 5, 7, 10, 15, 20, 30)
TEST_COUNTS = (6048, 6471, 7199)


def selection_starts(test_start, lag):
    """Return the latest two whole Wednesday weeks with mature outcomes."""
    if test_start not in TESTS or lag not in LAGS:
        raise ValueError("Outside version 1 calendar")
    latest = test_start - WEEK
    while latest + WEEK + timedelta(days=lag) > test_start:
        latest -= WEEK
    return latest - WEEK, latest


def protocol_digest():
    """Use the sealed original for local evidence and the release copy elsewhere."""
    folder = Path(__file__).resolve().parents[1] / "data/private/phase2_evidence"
    original = folder / "docs/xente_policy_validation.md"
    record = folder / "protocol.sha256"
    if not original.exists() and not record.exists():
        return PUBLIC_SHA256
    expected = record.read_text(encoding="ascii").strip()
    if sha256(original.read_text(encoding="utf-8").encode()).hexdigest() != expected:
        raise ValueError("Version 1 text changed. Record a separate protocol amendment.")
    return expected


def verify():
    protocol = (Path(__file__).resolve().parents[1] / "docs" /
                "xente_policy_validation.md").read_text(encoding="utf-8")
    # Release copy omits empirical pilot details. Keep the original run digest.
    if sha256(protocol.encode("utf-8")).hexdigest() != PUBLIC_SHA256:
        raise ValueError("Published protocol changed")
    protocol_digest()
    scenarios = set(product(LAGS, CAPS, COSTS, UNITS))
    if len(scenarios) != 72 or PRIMARY not in scenarios:
        raise ValueError("Scenario coverage changed")
    if len(set(product(TESTS, scenarios, METHODS))) != 1296:
        raise ValueError("Incomplete weekly policy schedule")
    if sum(TEST_COUNTS) != 19718 or len(TESTS) != len(TEST_COUNTS):
        raise ValueError("Unexpected test cohort")
    for start, count in zip(TESTS, TEST_COUNTS, strict=True):
        cells = [f"{start.day} Jan"]
        for lag in (7, 14):
            dates = selection_starts(start, lag)
            cells.append(" and ".join(f"{day.day} {'Dec' if day.month == 12 else 'Jan'}"
                                      for day in dates))
        cells.append(f"{count:,}")
        if "| " + " | ".join(cells) + " |" not in protocol:
            raise ValueError("Protocol does not match the calendar")
        if selection_starts(start, 1) != selection_starts(start, 7):
            raise ValueError("One- and seven-day selection weeks differ")
    for start, lag in product(TESTS, LAGS):
        first, last = selection_starts(start, lag)
        maturity = start - timedelta(days=lag)
        if not (first + WEEK == last and last + WEEK <= maturity < last + 2 * WEEK
                and start + WEEK <= END and start.weekday() == 2
                and first - timedelta(days=lag) > date(2018, 11, 15)):
            raise ValueError("Invalid maturity or time boundary")
        print(f"Test {start} | lag {lag:2d} | select {first} and {last} | train before {maturity}")
    print("3 weeks x 72 scenarios x 6 methods = 1,296 planned rows. No data or models loaded.")


if __name__ == "__main__":
    verify()
