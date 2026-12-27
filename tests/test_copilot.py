from datetime import date

import pytest

from src.serving.evidence import evidence, verify, history
from src.copilot.investigation import Investigation
from scripts import evaluate_copilot as evaluation


def test_live_selection_without_network(monkeypatch, capsys):
    dispatched = []

    def fake_pilot(index):
        question, topic = evaluation.QUESTIONS[index]
        dispatched.append(question)
        return evidence(topic), None, 0

    monkeypatch.setattr(evaluation, "pilot", fake_pilot)
    evaluation.evaluate("live")
    assert len(set(dispatched)) == len(dispatched) == 89
    assert "Explain the known repayments at application." not in dispatched
    assert "completed 89 errors 0" in capsys.readouterr().out


def test_pause_and_recovery():
    expected = evidence("fraud")
    bad = dict(expected.model_dump(), fact="Invented blacklist hit")
    session = Investigation("r1", expected, bad)
    assert session.pending["__interrupt__"][0].value == expected.model_dump()
    with pytest.raises(PermissionError):
        session.resume("r2", True)
    result = session.resume("r1", False)
    assert result["fallback"] and not result["reviewed"]
    with pytest.raises(PermissionError):
        session.resume("r1", True)


def test_private_fields_and_future_repayments():
    draft = evidence("credit")
    assert verify(draft, dict(draft.model_dump(), private="extra"))[1]
    assert history(date(2020, 7, 10), [date(2020, 7, 12)]) == ()
    assert evidence("regulation").citation is None
