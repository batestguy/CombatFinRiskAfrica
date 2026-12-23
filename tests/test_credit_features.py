"""Run with the isolated credit build environment."""
import pandas as pd
import pytest

duckdb = pytest.importorskip("duckdb")
from scripts.credit_features import FIELDS, ROOT, validate


def test_credit_contract():
    data = pd.DataFrame([["a", "x", "2017-07-01 12:00:00"]], columns=FIELDS)
    assert len(validate(data)) == 1
    for bad in (data.drop(columns="creationdate"), data.assign(customerid=" "),
                data.assign(creationdate=None), pd.concat([data, data]),
                pd.concat([data, data.assign(systemloanid="b")])):
        with pytest.raises(ValueError):
            validate(bad, applications=True)


def test_credit_history_cutoff():
    sql = (ROOT / "dbt_project/models/gold/feature_credit_pit.sql").read_text()
    for table in ("applications", "history"):
        sql = sql.replace("{{ ref('" + table + "') }}", table)
    with duckdb.connect() as con:
        con.execute("create table applications(loan_id varchar, customer_id varchar, created_at timestamp)")
        con.execute("insert into applications values ('a','x','2017-07-02'), ('b','y','2017-07-02')")
        con.execute("create table history(loan_id varchar, customer_id varchar, created_at timestamp, available_at timestamp)")
        con.execute("insert into history values ('p','x','2017-07-01','2017-07-01')")
        expected = con.execute(sql + " order by a.loan_id").fetchall()
        assert [row[2] for row in expected] == [1, 0]
        assert expected[1][3] is None
        con.execute("""insert into history values
            ('late','x','2017-06-30','2017-07-03'),
            ('tie','x','2017-07-02','2017-07-02'),
            ('future','x','2017-07-03','2017-07-03'),
            ('same','x','2017-07-01','2017-07-02'),
            ('a','x','2017-06-01','2017-06-01'),
            ('other','z','2017-07-01','2017-07-01')""")
        assert con.execute(sql + " order by a.loan_id").fetchall() == expected
