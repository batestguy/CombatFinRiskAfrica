"""Build the private credit timing features from the two permitted loan files."""
import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pandas as pd

from scripts.split_feasibility import ROOT, load

SOURCE = "data-science-nigeria-challenge-1-loan-default-prediction"
FIELDS = ["systemloanid", "customerid", "creationdate"]


def validate(frame, applications=False):
    if list(sorted(frame.columns)) != sorted(FIELDS) or frame.empty:
        raise ValueError("Unexpected credit input schema")
    if frame.isna().any().any() or not frame.systemloanid.is_unique:
        raise ValueError("Missing field or repeated loan key")
    if applications and not frame.customerid.is_unique:
        raise ValueError("Repeated application customer")
    for field in FIELDS[:2]:
        if frame[field].astype(str).str.strip().eq("").any():
            raise ValueError("Blank identifier")
    observed = pd.to_datetime(frame.creationdate, format="ISO8601")
    if observed.isna().any() or observed.dt.tz is not None:
        raise ValueError("Missing creation time")
    return frame.assign(available_at=observed)


def main():
    folder = ROOT / "data/private/credit"
    folder.mkdir(parents=True, exist_ok=True)
    tables = {}
    for name, source in (("applications", "trainperf"), ("history", "trainprevloans")):
        frame, digest = load(SOURCE, source, "systemloanid", FIELDS)
        tables[name] = validate(frame, name == "applications")
    with duckdb.connect() as con:
        for name, frame in tables.items():
            con.from_df(frame).write_parquet(str(folder / f"{name}.parquet"))
            print(name, len(frame), "rows, unique loan keys, complete fields")
    (folder / "source.sha256").write_text(digest, encoding="ascii")
    dbt = Path(sys.executable).with_name("dbt.exe" if sys.platform == "win32" else "dbt")
    subprocess.run([str(dbt), "build", "--project-dir", "dbt_project",
                    "--profiles-dir", "dbt_project"], cwd=ROOT, check=True,
                   env={**os.environ, "DBT_SEND_ANONYMOUS_USAGE_STATS": "false"})


if __name__ == "__main__":
    main()
