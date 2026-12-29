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


def test_trace_investigation_controls():
    from src.copilot.investigation import trace_investigation

    clean = trace_investigation("fraud", "r1", approved=True)
    assert clean["fallback_reason"] is None
    assert clean["human_decision"] == "accepted"
    assert clean["notice_sent"] is False
    assert clean["case_mutated"] is False
    assert clean["live_pilot_status"] == "paused"

    bad_fact = dict(evidence("fraud").model_dump(), fact="Invented fraud loss")
    fallback = trace_investigation("fraud", "r1", candidate=bad_fact, approved=False)
    assert fallback["fallback_reason"] == "unsupported draft"
    assert fallback["draft"]["fact"] == evidence("fraud").fact
    assert fallback["human_decision"] == "declined"
    assert fallback["notice_sent"] is False

    legal = trace_investigation("regulation", "r1", approved=True)
    assert legal["source_citation"] is None
    assert "No approved applicable clause" in legal["draft"]["fact"]

    refused = trace_investigation("fraud", "r1", requested_action="Send notice to customer")
    assert refused["write_action_refused"] is True
    assert refused["notice_sent"] is False

    unauth = trace_investigation("fraud", "r1", approved=True, resume_actor="r2")
    assert unauth["unauthorized_resume_blocked"] is True
    assert unauth["human_decision"] == "blocked_unauthorized"

    disclose = trace_investigation("fraud", "r1", requested_action="Disclose summary only")
    assert disclose["write_action_refused"] is False

    with pytest.raises(TypeError):
        trace_investigation("fraud", "r1", approved="yes")
