"""Read-only search of a separately curated PostgreSQL relation."""

SQL = """
SELECT title, version, locator, source_url, excerpt FROM reviewed_clauses
WHERE approved IS TRUE AND jurisdiction = %s AND access_scope = %s
AND effective <= %s AND (expires IS NULL OR expires > %s)
AND to_tsvector('english', excerpt) @@ plainto_tsquery('english', %s)
ORDER BY title, version, locator LIMIT 2
"""


def search(connection, jurisdiction, scope, as_of, terms):
    if scope != "fictional" or jurisdiction not in {"NG", "UG"}:
        return None
    with connection.transaction():
        connection.execute("SET TRANSACTION READ ONLY")
        rows = connection.execute(
            SQL, (jurisdiction, scope, as_of, as_of, terms)
        ).fetchall()
    if len(rows) != 1 or not all(rows[0]):
        return None
    title, version, locator, url, excerpt = rows[0]
    return {"citation": f"{title} · {version} · {locator} · {url}", "evidence": excerpt}
