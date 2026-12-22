# Payment records and amount precision

The [source definitions](../docs/label_provenance.md) distinguish a payment
key from an investigation. Keep each original payment. A shared processing
batch or matching fields do not establish duplicate transactions. Never
merge customers using these fields.

The diagnostic checks archive fingerprints, keys, missing values, units,
repeated batches, equal non-key fields, class agreement and possible
changes to historical activity. It excludes outcomes from matching. A
hypothetical alternative counts exact matches once in earlier history.
Every original payment remains in the evaluation. Counts exclude peers
at the same instant and retain the lower time boundary.

Preserve the signed Amount at source precision. Compare with Value using
exact hundredths for arithmetic only. The [initial audit](xente_quality.md)
documents discrepancies. Do not silently round to the demonstration's
integer interface. Provider confirmation remains necessary.

Run `python -m scripts.audit_integrity` with authorized archives or
`python -m pytest -q tests/test_audit_integrity.py` with fictional records.
The optional --chart switch uses matplotlib. Keep new results private.
