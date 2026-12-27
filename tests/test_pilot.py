from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from contextlib import closing

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


@pytest.fixture
def pilot_dir():
    with TemporaryDirectory() as folder:
        yield Path(folder)

from src.copilot import ledger as l

DAY = datetime(2026, 12, 27, tzinfo=UTC)
USAGE = dict(prompt_cache_hit_tokens=10, prompt_cache_miss_tokens=90,
             completion_tokens=20, prompt_tokens=100, total_tokens=120)


def test_serializes_and_survives_timeout(pilot_dir):
    path = pilot_dir / "pilot"
    l.initialize(path)

    def attempt(_):
        try:
            return l.reserve(path, DAY)
        except ValueError:
            return None

    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(attempt, range(12))).count(1) == 1
    l.uncertain(path, 1, 30000)
    with pytest.raises(FileExistsError):
        l.initialize(path)
    with pytest.raises(ValueError):
        l.reserve(path, DAY)
    with pytest.raises(ValueError):
        l.reconcile(path, 1, dict(USAGE, total_tokens=5), 3)
    assert l.reconcile(path, 1, USAGE, 5) == 25530
    with pytest.raises(ValueError):
        l.reconcile(path, 1, USAGE, 5)
    assert l.reserve(path, DAY) == 2


def test_stale_or_exhausted(pilot_dir):
    path = pilot_dir / "pilot"
    l.initialize(path)
    with pytest.raises(ValueError):
        l.reserve(path, DAY.replace(day=28))
    with closing(l.connect(path)) as db, db:
        db.execute("INSERT INTO calls(started,model,held,status) VALUES('x','x',?,'settled')",
                   (l.LIMIT - l.RESERVE + 1,))
    with pytest.raises(ValueError):
        l.reserve(path, DAY)

