"""Labelled fictional payment network analysis at decision time (Stage 6).

Uses ONLY fictional demonstration records. Explicitly forbids joining Xente
and SuperLender identities and excludes simultaneous or future events.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal

StudyName = Literal["fictional_demo", "xente", "superlender"]
IdentifierType = Literal["device", "account", "agent_terminal"]


@dataclass(frozen=True)
class NetworkEvent:
    event_id: str
    study: StudyName
    customer_id: str
    case_id: str | None
    event_time_utc: datetime
    amount_ugx: int
    identifier_type: IdentifierType
    identifier_id: str
    flagged: bool
    note: str = ""


def _t(hour: int, minute: int, second: int = 0) -> datetime:
    return datetime(2026, 1, 14, hour, minute, second, tzinfo=UTC)


# Labelled fictional demonstration events aligned to payment_review.html cases.
# Includes a benign shared mobile-money agent terminal (AGT-KLA-04) used by
# unflagged customers so visitors can see why sharing an identifier != fraud.
FICTIONAL_NETWORK_EVENTS: tuple[NetworkEvent, ...] = (
    NetworkEvent("NET-01", "fictional_demo", "CUST-A", "FR-1048", _t(9, 10), 42000, "device", "DEV-901", True, "Earlier burst payment"),
    NetworkEvent("NET-02", "fictional_demo", "CUST-B", "FR-1049", _t(9, 22), 37500, "device", "DEV-901", True, "Same device before cutoff"),
    NetworkEvent("NET-03", "fictional_demo", "CUST-A", "FR-1048", _t(9, 34), 68000, "account", "ACC-44", True, "Shared payout account"),
    NetworkEvent("NET-04", "fictional_demo", "CUST-C", "FR-1052", _t(9, 41), 210000, "account", "ACC-44", True, "High-value payment on shared account"),
    NetworkEvent("NET-05", "fictional_demo", "CUST-D", None, _t(9, 18), 8500, "agent_terminal", "AGT-KLA-04", False, "Benign shared kiosk customer"),
    NetworkEvent("NET-06", "fictional_demo", "CUST-E", None, _t(9, 27), 12000, "agent_terminal", "AGT-KLA-04", False, "Benign shared kiosk customer"),
    NetworkEvent("NET-07", "fictional_demo", "CUST-F", None, _t(9, 38), 6000, "agent_terminal", "AGT-KLA-04", False, "Benign shared kiosk customer"),
    NetworkEvent("NET-08", "fictional_demo", "CUST-G", "FR-1050", _t(9, 46), 82000, "device", "DEV-312", True, "Isolated single-customer device"),
    NetworkEvent("NET-09", "fictional_demo", "CUST-H", "FR-1051", _t(10, 4), 18000, "device", "DEV-777", True, "Demo list match; arrives after 10:00"),
    NetworkEvent("NET-10", "fictional_demo", "CUST-B", "FR-1049", _t(10, 15), 29000, "account", "ACC-44", True, "Future link at 10:00; visible by 10:24"),
    NetworkEvent("NET-11", "fictional_demo", "CUST-E", None, _t(10, 24), 11500, "agent_terminal", "AGT-KLA-04", False, "Simultaneous at 10:24 UTC (excluded)"),
)


def build_decision_time_network(
    events: tuple[NetworkEvent, ...] | list[NetworkEvent],
    cutoff_utc: datetime,
    identifier_filter: IdentifierType | None = None,
) -> dict[str, Any]:
    """Build shared-identifier edges strictly before ``cutoff_utc``."""
    utc_offset = _t(0, 0).utcoffset()
    if cutoff_utc.tzinfo is None or cutoff_utc.utcoffset() != utc_offset:
        raise ValueError("cutoff_utc must be timezone-aware UTC")

    studies = {event.study for event in events}
    if "xente" in studies and "superlender" in studies:
        raise ValueError("Cross-study joins between Xente and SuperLender are forbidden")
    if studies and studies != {"fictional_demo"}:
        raise ValueError("Only labelled fictional_demo events are permitted here")

    included: list[NetworkEvent] = []
    excluded: list[NetworkEvent] = []
    for event in events:
        if event.event_time_utc.tzinfo is None or event.event_time_utc.utcoffset() != utc_offset:
            raise ValueError("event_time_utc must be timezone-aware UTC")
        if identifier_filter and event.identifier_type != identifier_filter:
            continue
        if event.event_time_utc < cutoff_utc:
            included.append(event)
        else:
            excluded.append(event)

    by_identifier: dict[tuple[IdentifierType, str], list[NetworkEvent]] = defaultdict(list)
    for event in sorted(included, key=lambda e: (e.event_time_utc, e.event_id)):
        by_identifier[(event.identifier_type, event.identifier_id)].append(event)

    nodes: dict[str, dict[str, Any]] = {}
    for event in included:
        entry = nodes.setdefault(
            event.customer_id,
            {
                "customer_id": event.customer_id,
                "case_ids": set(),
                "event_ids": [],
                "flagged": False,
                "identifiers": set(),
            },
        )
        if event.case_id:
            entry["case_ids"].add(event.case_id)
        entry["event_ids"].append(event.event_id)
        entry["flagged"] = entry["flagged"] or event.flagged
        entry["identifiers"].add(f"{event.identifier_type}:{event.identifier_id}")

    edges: list[dict[str, Any]] = []
    adjacency: dict[str, set[str]] = defaultdict(set)
    for (id_type, id_value), group in sorted(by_identifier.items()):
        customers = sorted({e.customer_id for e in group})
        if len(customers) < 2:
            continue
        for i in range(len(customers)):
            for j in range(i + 1, len(customers)):
                a, b = customers[i], customers[j]
                support = [e for e in group if e.customer_id in (a, b)]
                earliest = max(
                    min(e.event_time_utc for e in support if e.customer_id == a),
                    min(e.event_time_utc for e in support if e.customer_id == b),
                )
                edges.append(
                    {
                        "customer_a": a,
                        "customer_b": b,
                        "identifier_type": id_type,
                        "identifier_id": id_value,
                        "earliest_shared_utc": earliest.isoformat(),
                        "supporting_event_ids": [e.event_id for e in support],
                        "benign_context": id_type == "agent_terminal",
                    }
                )
                adjacency[a].add(b)
                adjacency[b].add(a)

    # Connected components among included customers.
    visited: set[str] = set()
    components: list[dict[str, Any]] = []
    for customer in sorted(nodes):
        if customer in visited:
            continue
        stack = [customer]
        members: list[str] = []
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            members.append(cur)
            stack.extend(sorted(adjacency.get(cur, ())))
        members.sort()
        member_set = set(members)
        flagged_count = sum(1 for m in members if nodes[m]["flagged"])
        comp_edges = [
            e for e in edges if e["customer_a"] in member_set and e["customer_b"] in member_set
        ]
        all_benign = bool(comp_edges) and all(e["benign_context"] for e in comp_edges)
        components.append(
            {
                "members": members,
                "size": len(members),
                "flagged_members": flagged_count,
                "pattern": (
                    "isolated"
                    if len(members) == 1
                    else "benign_shared_terminal"
                    if all_benign and flagged_count == 0
                    else "mixed_shared_terminal"
                    if all_benign
                    else "concentrated_shared_identifier"
                ),
            }
        )

    formatted_nodes = [
        {
            "customer_id": n["customer_id"],
            "case_ids": sorted(n["case_ids"]),
            "event_ids": n["event_ids"],
            "flagged": n["flagged"],
            "identifiers": sorted(n["identifiers"]),
        }
        for n in sorted(nodes.values(), key=lambda x: x["customer_id"])
    ]

    return {
        "study": "fictional_demo",
        "cutoff_utc": cutoff_utc.isoformat(),
        "identifier_filter": identifier_filter or "all",
        "included_events": len(included),
        "excluded_simultaneous_or_future_events": len(excluded),
        "excluded_event_ids": [e.event_id for e in excluded],
        "nodes": formatted_nodes,
        "edges": edges,
        "components": components,
        "caveat": (
            "Shared identifiers alone do not establish fraud. "
            "Benign shared mobile-money agents serve many unrelated customers. "
            "Never link Ugandan Xente records with SuperLender loan records."
        ),
    }
