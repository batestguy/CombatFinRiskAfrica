from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from contextlib import closing

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from src.copilot import ledger as l
from scripts import copilot_preview


@pytest.fixture
def pilot_dir():
    with TemporaryDirectory() as folder:
        yield Path(folder)


DAY = datetime(2026, 12, 27, tzinfo=UTC)
USAGE = dict(
    prompt_cache_hit_tokens=10,
    prompt_cache_miss_tokens=90,
    completion_tokens=20,
    prompt_tokens=100,
    total_tokens=120,
)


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
        db.execute(
            "INSERT INTO calls(started,model,held,status) VALUES('x','x',?,'settled')",
            (l.LIMIT - l.RESERVE + 1,),
        )
    with pytest.raises(ValueError):
        l.reserve(path, DAY)


def test_preview_never_dispatches_on_hold(pilot_dir, monkeypatch):
    path = pilot_dir / "preview"
    monkeypatch.setattr(l, "PILOT", path)
    monkeypatch.setattr(l, "now", lambda: DAY)
    monkeypatch.setattr(copilot_preview.provider, "pilot", lambda _: pytest.fail("dispatch"))
    assert "unavailable" in copilot_preview.preview(True)[0]
    assert not path.exists()
    l.initialize(path)
    assert "No request made" in copilot_preview.preview()[0]
    l.reserve(path, DAY)
    page, verified = copilot_preview.preview(True)
    assert not verified and "Billing review required" in page
    with closing(l.connect(path)) as db:
        assert db.execute("SELECT status, held FROM calls").fetchall() == [
            ("pending", l.RESERVE)
        ]


@pytest.mark.parametrize("browser_result", [False, True])
@pytest.mark.parametrize(
    "failure", ["timeout", "version", "exhausted", "success", "invented"]
)
def test_provider_boundary(pilot_dir, monkeypatch, failure, browser_result):
    from langchain_openai import ChatOpenAI
    from scripts.evaluate_copilot import mock
    from src.copilot.provider import pilot
    from src.serving.evidence import evidence

    path = pilot_dir / "ledger"
    monkeypatch.setattr(l, "PILOT", path)
    monkeypatch.setattr(l, "now", lambda: DAY)
    for name in (
        "CI",
        "OPENAI_PROXY",
        "OPENAI_API_BASE",
        "LANGCHAIN_TRACING_V2",
        "LANGSMITH_TRACING",
        "OPENAI_BASE_URL",
        "DEEPSEEK_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)
    assert pilot(0)[1] == "offline"
    with pytest.raises(ValueError):
        pilot(-1)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "fictional")
    assert pilot(0)[1] == "budget unavailable"
    l.initialize(path)
    if failure == "exhausted":
        with closing(l.connect(path)) as db, db:
            db.execute(
                "INSERT INTO calls(started,model,held,status) VALUES('x','x',?,'settled')",
                (l.LIMIT,),
            )
    seen = []

    class Fake:
        async def ainvoke(self, messages):
            from src.copilot.questions import QUESTIONS

            assert messages[1][1].splitlines()[0] == QUESTIONS[0][0]
            assert "demo/credit/v1" in messages[1][1]
            seen.append(messages)
            if failure == "timeout":
                raise TimeoutError
            result = mock(evidence("fraud" if failure == "invented" else "credit"))
            result.response_metadata = {
                "model_name": "other" if failure == "version" else l.VERSION,
                "token_usage": USAGE,
            }
            return result

    def bind(self, tools):
        assert self.max_retries == 0 and len(tools) == 6
        assert self.openai_api_base == "https://api.deepseek.com"
        return Fake()

    monkeypatch.setattr(ChatOpenAI, "bind_tools", bind)
    if not browser_result:
        draft, reason, cost = pilot(0)
        assert draft == evidence("credit")
        assert len(seen) == int(failure != "exhausted")
        if failure in ("timeout", "version"):
            assert pilot(0)[1] == "budget unavailable"
            assert cost is None
        elif failure == "exhausted":
            assert reason == "budget unavailable"
        else:
            assert cost == 25530
            assert bool(reason) == (failure == "invented")
        return
    page, verified = copilot_preview.preview(True)
    assert evidence("credit").fact in page
    assert verified == (failure == "success")
    assert ("Verified DeepSeek response" in page) == verified
    assert ("Offline template" in page) != verified
    assert len(seen) == int(failure != "exhausted")
    if failure in ("timeout", "version"):
        assert pilot(0)[1] == "budget unavailable"
        assert "No verified cost shown" in page
    elif failure == "exhausted":
        assert "Insufficient budget" in page
    else:
        assert "USD 0.000025530" in page
