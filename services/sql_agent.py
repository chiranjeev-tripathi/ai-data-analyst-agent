from __future__ import annotations
import re
import sqlite3
from pathlib import Path
from typing import Any
import pandas as pd
from services.gemini_client import generate_text
FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|VACUUM|REPLACE|TRUNCATE)\b",
    re.IGNORECASE,
)
def extract_sql(raw_text: str) -> str:
    text = (raw_text or "").strip()
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()
    return text.rstrip(";").strip()
def validate_readonly_sql(sql: str, max_rows: int = 200) -> tuple[bool, str, str]:
    cleaned = extract_sql(sql)
    if not cleaned:
        return False, "", "Empty SQL query."
    if ";" in cleaned:
        return False, "", "Multiple SQL statements are not allowed."
    if "--" in cleaned or "/*" in cleaned:
        return False, "", "SQL comments are not allowed."
    if not re.match(r"^(SELECT|WITH)\b", cleaned, flags=re.IGNORECASE):
        return False, "", "Only read-only SELECT or WITH queries are allowed."
    if FORBIDDEN_SQL.search(cleaned):
        return False, "", "Query contains a forbidden SQL keyword."
    if not re.search(r"\bLIMIT\b", cleaned, flags=re.IGNORECASE):
        cleaned = f"{cleaned} LIMIT {int(max_rows)}"
    return True, cleaned, ""
def generate_sql_from_question(
    question: str,
    schema_text: str,
    table_name: str,
    model: str = "gemini-3.5-flash-lite",
) -> dict[str, Any]:
    system_instruction = (
        "You are a SQLite SQL generator. Return ONLY one valid read-only SQLite SELECT query "
        "using the exact table and column names from the schema. No markdown, no explanation."
    )
    prompt = (
        f"Target table: {table_name}\n"
        f"Schema:\n{schema_text}\n\n"
        f"Question: {question}"
    )
    res = generate_text(
        prompt=prompt,
        model=model,
        system_instruction=system_instruction,
        temperature=0.0,
    )
    if not res.get("ok"):
        return {"ok": False, "sql": "", "error": res.get("error") or "LLM call failed."}
    sql = extract_sql(res.get("text") or "")
    ok, safe_sql, err = validate_readonly_sql(sql)
    if not ok:
        return {"ok": False, "sql": sql, "error": err}
    return {"ok": True, "sql": safe_sql, "error": None}
def run_readonly_query(db_path: str | Path, sql: str, max_rows: int = 200) -> tuple[pd.DataFrame, str]:
    ok, safe_sql, err = validate_readonly_sql(sql, max_rows=max_rows)
    if not ok:
        raise ValueError(err)
    uri = f"file:{Path(db_path).resolve().as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        df = pd.read_sql_query(safe_sql, conn)
    return df, safe_sql
