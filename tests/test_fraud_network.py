"""Tests for Stage 6 fictional decision-time fraud network analysis."""

from datetime import UTC, datetime

import pytest

from src.models.fraud.network_demo import (
    FICTIONAL_NETWORK_EVENTS,
    NetworkEvent,
    build_decision_time_network,
)


def test_cutoff_excludes_simultaneous_and_future_events():
    early = build_decision_time_network(
        FICTIONAL_NETWORK_EVENTS,
        cutoff_utc=datetime(2026, 1, 14, 10, 0, tzinfo=UTC),
    )
    assert "NET-09" in early["excluded_event_ids"]
    assert "NET-10" in early["excluded_event_ids"]
    assert "NET-11" in early["excluded_event_ids"]
    assert early["excluded_simultaneous_or_future_events"] == 3
    for edge in early["edges"]:
        assert set(edge["supporting_event_ids"]).isdisjoint({"NET-09", "NET-10", "NET-11"})

    later = build_decision_time_network(
        FICTIONAL_NETWORK_EVENTS,
        cutoff_utc=datetime(2026, 1, 14, 10, 24, tzinfo=UTC),
    )
    # NET-11 is simultaneous with 10:24 UTC so must still be excluded.
    assert later["excluded_event_ids"] == ["NET-11"]
    assert any(
        e["identifier_id"] == "ACC-44" and {e["customer_a"], e["customer_b"]} == {"CUST-B", "CUST-C"}
        for e in later["edges"]
    )


def test_benign_shared_terminal_present_and_labeled():
    result = build_decision_time_network(
        FICTIONAL_NETWORK_EVENTS,
        cutoff_utc=datetime(2026, 1, 14, 10, 24, tzinfo=UTC),
        identifier_filter="agent_terminal",
    )
    assert result["edges"]
    assert all(edge["benign_context"] is True for edge in result["edges"])
    assert any(c["pattern"] == "benign_shared_terminal" for c in result["components"])


def test_cross_study_joins_forbidden():
    mixed = [
        NetworkEvent("X1", "xente", "C1", None, datetime(2026, 1, 14, 9, 0, tzinfo=UTC), 1000, "device", "D1", False),
        NetworkEvent("S1", "superlender", "C2", None, datetime(2026, 1, 14, 9, 5, tzinfo=UTC), 1000, "device", "D1", False),
    ]
    with pytest.raises(ValueError, match="Cross-study joins"):
        build_decision_time_network(mixed, cutoff_utc=datetime(2026, 1, 14, 10, 0, tzinfo=UTC))


def test_naive_cutoff_rejected():
    with pytest.raises(ValueError, match="timezone-aware UTC"):
        build_decision_time_network(FICTIONAL_NETWORK_EVENTS, cutoff_utc=datetime(2026, 1, 14, 10, 0))


def test_naive_event_timestamp_rejected():
    bad = [NetworkEvent("N1", "fictional_demo", "C1", None, datetime(2026, 1, 14, 9, 0), 1000, "device", "D1", False)]
    with pytest.raises(ValueError, match="event_time_utc"):
        build_decision_time_network(bad, cutoff_utc=datetime(2026, 1, 14, 10, 0, tzinfo=UTC))
