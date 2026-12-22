# Shared identifiers · feasibility

Do not infer identity, relationships or fraud from shared identifiers.
For each payment count distinct other customer IDs with strictly earlier
starts under the same account or subscription. Update all histories after
processing each set of simultaneous starts. Empty history is left-censored.

Full-period concentration is descriptive only. It uses later information.
Provider semantics, permission and real-time availability remain unresolved.
Both inputs stay excluded. Incremental predictive value is untested.

Run `python -m scripts.xente_links` for the private annotated comparison.
Run `python -m pytest -q tests/test_xente_links.py` for fictional cases.
