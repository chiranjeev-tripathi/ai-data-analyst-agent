from __future__ import annotations
import re
import sqlite3
from pathlib import Path
from typing import Any
import pandas as pd
def sanitize_table_name(name: str) -> str:
    stem = Path(name).stem.lower()
    cleaned = re.sub(r"[^a-z0-9_]+", "_", stem).strip("_")
    if not cleaned:
        cleaned = "dataset"
    if cleaned[0].isdigit():
        cleaned = f"t_{cleaned}"
    return cleaned
def load_df_to_sqlite(
    df: pd.DataFrame,
    table_name: str = "sales",
    db_path: str | Path = "data/analyst.db",
) -> tuple[str, Path]:
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    safe_table = sanitize_table_name(table_name)
    prepared = df.copy()
    # Normalize column names slightly for cleaner SQL identifiers
    prepared.columns = [
        re.sub(r"[^a-zA-Z0-9_]+", "_", str(c).strip()).strip("_") or f"col_{i}"
        for i, c in enumerate(prepared.columns)
    ]
    # Convert datetime/object-like columns safely for SQLite
    for col in prepared.columns:
        if pd.api.types.is_datetime64_any_dtype(prepared[col]):
            prepared[col] = prepared[col].dt.strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(db_file) as conn:
        prepared.to_sql(safe_table, conn, if_exists="replace", index=False)
    return safe_table, db_file
def get_schema_info(db_path: str | Path = "data/analyst.db") -> dict[str, list[dict[str, Any]]]:
    db_file = Path(db_path)
    if not db_file.exists():
        return {}
    schema: dict[str, list[dict[str, Any]]] = {}
    with sqlite3.connect(db_file) as conn:
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]
        for table in tables:
            cols = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
            schema[table] = [
                {
                    "cid": c[0],
                    "name": c[1],
                    "type": c[2],
                    "notnull": bool(c[3]),
                    "pk": bool(c[5]),
                }
                for c in cols
            ]
    return schema
def format_schema_prompt(schema: dict[str, list[dict[str, Any]]]) -> str:
    if not schema:
        return "No tables loaded."
    lines: list[str] = []
    for table, cols in schema.items():
        col_defs = ", ".join(f"{c['name']} ({c['type'] or 'ANY'})" for c in cols)
        lines.append(f"Table {table}: {col_defs}")
    return "\n".join(lines)
def run_readonly_query(
    sql: str,
    db_path: str | Path = "data/analyst.db",
    max_rows: int = 200,
) -> pd.DataFrame:
    cleaned = sql.strip().rstrip(";")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, flags=re.IGNORECASE):
        raise ValueError("Only read-only SELECT or WITH queries are allowed.")
    db_file = Path(db_path)
    with sqlite3.connect(f"file:{db_file.resolve()}?mode=ro", uri=True) as conn:
        df = pd.read_sql_query(cleaned, conn)
    return df.head(max_rows)
