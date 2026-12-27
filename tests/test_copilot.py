from datetime import date

import pytest

from src.serving.evidence import evidence, verify, history
from src.copilot.investigation import Investigation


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
