"""Exercise the actual PostgreSQL query inside an isolated disposable container."""

import subprocess

from src.copilot.clauses import SQL


def main():
    sql = SQL
    for i in range(1, 6):
        sql = sql.replace("%s", f"${i}", 1)
    fixture = (
        """
    CREATE TEMP TABLE reviewed_clauses (
        title text, version text, locator text, source_url text, excerpt text,
        approved boolean, jurisdiction text, access_scope text, effective date, expires date);
    INSERT INTO reviewed_clauses VALUES
        ('Demo','v1','§1','https://example.org','review receipt',true,'NG','fictional','2026-01-01',null),
        ('Expired','v1','§1','x','review receipt',true,'NG','fictional','2025-01-01','2026-01-01'),
        ('Draft','v1','§1','x','review receipt',false,'NG','fictional','2025-01-01',null);
    PREPARE find_clause(text,text,date,date,text) AS """
        + sql
        + """;
    BEGIN READ ONLY;
    EXECUTE find_clause('NG','fictional','2026-12-27','2026-12-27','receipt');
    EXECUTE find_clause('UG','fictional','2026-12-27','2026-12-27','receipt');
    EXECUTE find_clause('NG','private','2026-12-27','2026-12-27','receipt');
    COMMIT;
    """
    )
    result = subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            "finrisk-clauses-check",
            "psql",
            "-XqAt",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "postgres",
        ],
        input=fixture.encode(),
        capture_output=True,
        check=True,
    )
    if (
        result.stdout.decode().strip()
        != "Demo|v1|§1|https://example.org|review receipt"
    ):
        raise RuntimeError("unexpected clause selection")
    print("One scoped fictional citation verified")


if __name__ == "__main__":
    main()
