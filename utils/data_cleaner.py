from __future__ import annotations
import pandas as pd
def clean_dataset(
    df: pd.DataFrame,
    *,
    strip_strings: bool = True,
    normalize_columns: bool = False,
    drop_duplicates: bool = True,
    drop_empty_rows: bool = True,
    missing_strategy: str = "none",  # "none" | "drop_rows" | "fill_numeric_median" | "fill_mode"
    parse_dates: bool = True,
) -> tuple[pd.DataFrame, list[str]]:
    """Return a cleaned copy of df and a human-readable changelog."""
    cleaned = df.copy()
    log: list[str] = []
    if normalize_columns:
        old_cols = cleaned.columns.tolist()
        new_cols = [
            str(c).strip().lower().replace(" ", "_").replace("-", "_")
            for c in old_cols
        ]
        if new_cols != old_cols:
            cleaned.columns = new_cols
            log.append("Normalized column names to snake_case.")
    if strip_strings:
        obj_cols = cleaned.select_dtypes(include=["object", "string"]).columns
        stripped_count = 0
        for col in obj_cols:
            before = cleaned[col]
            after = before.where(before.isna(), before.astype(str).str.strip())
            if not before.equals(after):
                cleaned[col] = after
                stripped_count += 1
        if stripped_count:
            log.append(f"Trimmed whitespace in {stripped_count} text column(s).")
    if drop_empty_rows:
        before_rows = len(cleaned)
        cleaned = cleaned.dropna(how="all")
        removed = before_rows - len(cleaned)
        if removed:
            log.append(f"Dropped {removed} completely empty row(s).")
    if drop_duplicates:
        before_rows = len(cleaned)
        cleaned = cleaned.drop_duplicates()
        removed = before_rows - len(cleaned)
        if removed:
            log.append(f"Removed {removed} duplicate row(s).")
    if missing_strategy == "drop_rows":
        before_rows = len(cleaned)
        cleaned = cleaned.dropna()
        removed = before_rows - len(cleaned)
        if removed:
            log.append(f"Dropped {removed} row(s) containing missing values.")
    elif missing_strategy == "fill_numeric_median":
        num_cols = cleaned.select_dtypes(include="number").columns
        filled = 0
        for col in num_cols:
            missing_ct = int(cleaned[col].isna().sum())
            if missing_ct:
                cleaned[col] = cleaned[col].fillna(cleaned[col].median())
                filled += missing_ct
        if filled:
            log.append(f"Filled {filled} numeric missing value(s) with column median.")
    elif missing_strategy == "fill_mode":
        filled = 0
        for col in cleaned.columns:
            missing_ct = int(cleaned[col].isna().sum())
            if missing_ct:
                modes = cleaned[col].mode(dropna=True)
                if not modes.empty:
                    cleaned[col] = cleaned[col].fillna(modes.iloc[0])
                    filled += missing_ct
        if filled:
            log.append(f"Filled {filled} missing value(s) with column mode.")
    if parse_dates:
        obj_cols = cleaned.select_dtypes(include=["object", "string"]).columns
        parsed_cols = 0
        for col in obj_cols:
            non_null = cleaned[col].dropna()
            if non_null.empty:
                continue
            converted = pd.to_datetime(non_null, errors="coerce", format="mixed")
            success_ratio = float(converted.notna().mean())
            if success_ratio >= 0.85:
                cleaned[col] = pd.to_datetime(cleaned[col], errors="coerce", format="mixed")
                parsed_cols += 1
        if parsed_cols:
            log.append(f"Parsed {parsed_cols} text column(s) as datetime.")
    cleaned = cleaned.reset_index(drop=True)
    return cleaned, log
