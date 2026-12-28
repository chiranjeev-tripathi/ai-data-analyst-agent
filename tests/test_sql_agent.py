from __future__ import annotations
import pandas as pd
import pytest
from services.sql_agent import (
    extract_sql,
    recommend_chart_spec,
    run_readonly_query,
    validate_readonly_sql,
)
from utils.db_manager import load_df_to_sqlite
def test_extract_sql_strips_fences_and_semicolon():
    raw = "```sql\nSELECT category, SUM(sales) FROM sales GROUP BY category;\n```"
    assert extract_sql(raw) == "SELECT category, SUM(sales) FROM sales GROUP BY category"
@pytest.mark.parametrize(
    "bad_sql",
    [
        "",
        "DROP TABLE sales",
        "DELETE FROM sales WHERE id = 1",
        "SELECT * FROM sales; DROP TABLE sales",
        "SELECT * FROM sales -- comment",
        "WITH d AS (DELETE FROM sales RETURNING *) SELECT * FROM d",
    ],
)
def test_validate_readonly_sql_blocks_unsafe_queries(bad_sql: str):
    ok, _, err = validate_readonly_sql(bad_sql)
    assert not ok
    assert err
def test_validate_readonly_sql_appends_limit():
    ok, safe_sql, err = validate_readonly_sql("SELECT * FROM sales", max_rows=50)
    assert ok
    assert err == ""
    assert safe_sql.endswith("LIMIT 50")
def test_run_readonly_query_against_sqlite(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    df = pd.DataFrame(
        {
            "category": ["Books", "Games", "Music"],
            "sales": [120.0, 240.0, 80.0],
        }
    )
    table, db_file = load_df_to_sqlite(df, table_name="sales.csv")
    out, executed = run_readonly_query(
        db_file,
        f"SELECT category, sales FROM {table} ORDER BY sales DESC",
        max_rows=10,
    )
    assert "LIMIT 10" in executed
    assert list(out["category"]) == ["Games", "Books", "Music"]
def test_recommend_chart_spec():
    df = pd.DataFrame({"category": ["A", "B"], "total": [10, 20]})
    assert recommend_chart_spec(df) == {"chart_type": "bar", "x": "category", "y": "total"}
