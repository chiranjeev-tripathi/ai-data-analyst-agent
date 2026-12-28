import os
import sys
import tempfile
from pathlib import Path
import pandas as pd
import streamlit as st
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
env_file = PROJECT_ROOT / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
st.set_page_config(
    page_title="AI Data Analyst Agent",
    page_icon="📊",
    layout="wide",
)
st.title("AI Data Analyst Agent")
st.caption("Stages 2–4: Upload CSV/Excel datasets, inspect quality, clean data, and visualize.")
try:
    from utils.data_loader import analyze_dataset, load_dataset
except Exception as exc:
    st.error("Failed to import `utils.data_loader`.")
    st.exception(exc)
    st.stop()
try:
    from utils.data_cleaner import clean_dataset
except Exception:
    clean_dataset = None
charts_import_error: Exception | None = None
db_import_error: Exception | None = None
try:
    from utils.db_manager import (
        format_schema_prompt,
        get_schema_info,
        load_df_to_sqlite,
    )
    db_available = True
except Exception as db_exc:
    format_schema_prompt = None
    get_schema_info = None
    load_df_to_sqlite = None
    db_available = False
    db_import_error = db_exc
gemini_import_error: Exception | None = None
try:
    from services.gemini_client import generate_text, get_gemini_api_key
    gemini_available = True
except Exception as gemini_exc:
    generate_text = None
    get_gemini_api_key = None
    gemini_available = False
    gemini_import_error = gemini_exc
try:
    import matplotlib.pyplot as plt
    from utils.chart_builder import (
        make_bar_chart,
        make_correlation_heatmap,
        make_histogram,
        make_scatter,
    )
    charts_available = True
except Exception as chart_exc:
    plt = None
    make_bar_chart = None
    make_correlation_heatmap = None
    make_histogram = None
    make_scatter = None
    charts_available = False
    charts_import_error = chart_exc
@st.cache_data(show_spinner="Loading and analyzing dataset...")
def _load_and_analyze_bytes(file_name: str, file_bytes: bytes) -> tuple[pd.DataFrame, dict]:
    suffix = Path(file_name).suffix.lower()
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(file_bytes)
            tmp_path = Path(tmp.name)
        df = load_dataset(str(tmp_path))
        analysis = analyze_dataset(df)
        return df, analysis
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
with st.sidebar:
    st.header("Dataset Upload")
    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=["csv", "xlsx", "xls"],
        help="Supports CSV, XLSX, and XLS files.",
    )
    preview_rows = st.number_input(
        "Preview rows",
        min_value=5,
        max_value=200,
        value=10,
        step=5,
    )
    st.divider()
    key_ok = bool(get_gemini_api_key()) if gemini_available and get_gemini_api_key else False
    st.caption(f"Gemini Key: {'Detected' if key_ok else 'Missing'}")
    st.caption(f"Root: `{PROJECT_ROOT}`")
if uploaded_file is None:
    for key in (
        "dataset_df",
        "dataset_analysis",
        "dataset_name",
        "clean_df",
        "clean_log",
        "db_table",
        "db_path",
        "db_schema_text",
    ):
        st.session_state.pop(key, None)
    st.info("Upload a CSV or Excel file from the sidebar or drop zone to begin.")
    st.stop()
file_bytes = uploaded_file.getvalue()
if not file_bytes:
    st.warning("The uploaded file is empty (0 bytes).")
    st.stop()
try:
    df, analysis = _load_and_analyze_bytes(uploaded_file.name, file_bytes)
except Exception as exc:
    st.error(f"Could not load `{uploaded_file.name}`.")
    st.exception(exc)
    st.stop()
if st.session_state.get("dataset_name") != uploaded_file.name:
    st.session_state.pop("clean_df", None)
    st.session_state.pop("clean_log", None)
st.session_state["dataset_df"] = df
st.session_state["dataset_analysis"] = analysis
st.session_state["dataset_name"] = uploaded_file.name
schema_text = "No schema loaded."
if db_available:
    active_df_for_db = st.session_state.get("clean_df")
    if active_df_for_db is None:
        active_df_for_db = df
    try:
        db_table, db_file = load_df_to_sqlite(active_df_for_db, table_name=uploaded_file.name)
        st.session_state["db_table"] = db_table
        st.session_state["db_path"] = str(db_file)
        schema = get_schema_info(db_file)
        schema_text = format_schema_prompt(schema)
        st.session_state["db_schema_text"] = schema_text
        with st.expander("Database Schema (SQLite)", expanded=False):
            st.caption(f"Table: `{db_table}` | File: `{db_file}`")
            st.code(schema_text, language="sql")
    except Exception as exc:
        st.warning("Could not sync dataset to SQLite.")
        st.exception(exc)
else:
    st.warning("`utils/db_manager.py` not available.")
    if db_import_error is not None:
        st.exception(db_import_error)
rows = int(analysis.get("rows", len(df)))
cols = int(analysis.get("columns", len(df.columns)))
missing_map = analysis.get("missing_values", {})
total_missing = int(sum(missing_map.values()))
duplicate_rows = int(analysis.get("duplicate_rows", 0))
m1, m2, m3, m4 = st.columns(4)
m1.metric("Rows", f"{rows:,}")
m2.metric("Columns", f"{cols:,}")
m3.metric("Missing Values", f"{total_missing:,}")
m4.metric("Duplicate Rows", f"{duplicate_rows:,}")
tab_preview, tab_stats, tab_schema, tab_clean, tab_charts, tab_llm = st.tabs(
    [
        "Preview",
        "Summary Statistics",
        "Schema & Missing Values",
        "Clean Data",
        "Charts",
        "Gemini LLM",
    ]
)
with tab_preview:
    st.subheader(f"Preview — `{uploaded_file.name}`")
    st.dataframe(df.head(int(preview_rows)), use_container_width=True)
with tab_stats:
    st.subheader("Numeric Summary Statistics")
    numeric_df = df.select_dtypes(include="number")
    if numeric_df.empty:
        st.info("No numeric columns detected in this dataset.")
    else:
        st.dataframe(numeric_df.describe().T, use_container_width=True)
    cat_df = df.select_dtypes(exclude="number")
    if not cat_df.empty:
        st.subheader("Non-Numeric Summary")
        st.dataframe(cat_df.describe().T, use_container_width=True)
with tab_schema:
    st.subheader("Columns, Data Types & Missingness")
    col_names = analysis.get("column_names", df.columns.tolist())
    dtypes_map = analysis.get("data_types", df.dtypes.astype(str).to_dict())
    schema_df = pd.DataFrame(
        {
            "column": [str(c) for c in col_names],
            "dtype": [str(dtypes_map.get(c, df[c].dtype)) for c in col_names],
            "missing_values": [int(missing_map.get(c, 0)) for c in col_names],
            "missing_%": [
                round((int(missing_map.get(c, 0)) / rows) * 100, 2) if rows else 0.0
                for c in col_names
            ],
            "unique_values": [int(df[c].nunique(dropna=True)) for c in col_names],
        }
    )
    st.dataframe(schema_df, use_container_width=True)
with tab_clean:
    st.subheader("Automated Data Cleaning")
    if clean_dataset is None:
        st.warning("`utils/data_cleaner.py` was not found. Create it to enable cleaning.")
    else:
        c1, c2, c3 = st.columns(3)
        strip_strings = c1.checkbox("Trim whitespace in text", value=True)
        normalize_columns = c2.checkbox("Normalize column names", value=False)
        parse_dates = c3.checkbox("Auto-parse date columns", value=True)
        c4, c5, c6 = st.columns(3)
        drop_empty_rows = c4.checkbox("Drop empty rows", value=True)
        drop_duplicates = c5.checkbox("Drop duplicate rows", value=True)
        missing_strategy = c6.selectbox(
            "Missing value handling",
            options=["none", "drop_rows", "fill_numeric_median", "fill_mode"],
        )
        col_apply, col_reset = st.columns([1, 5])
        if col_apply.button("Apply Cleaning", type="primary"):
            clean_df, changes = clean_dataset(
                df,
                strip_strings=strip_strings,
                normalize_columns=normalize_columns,
                drop_duplicates=drop_duplicates,
                drop_empty_rows=drop_empty_rows,
                missing_strategy=missing_strategy,
                parse_dates=parse_dates,
            )
            st.session_state["clean_df"] = clean_df
            st.session_state["clean_log"] = changes
            st.rerun()
        if st.session_state.get("clean_df") is not None and col_reset.button("Reset Cleaned Data"):
            st.session_state.pop("clean_df", None)
            st.session_state.pop("clean_log", None)
            st.rerun()
        active_clean_df = st.session_state.get("clean_df")
        if active_clean_df is not None:
            changes = st.session_state.get("clean_log", [])
            if changes:
                st.success("Applied: " + " | ".join(changes))
            else:
                st.info("No changes were needed for the selected options.")
            k1, k2, k3 = st.columns(3)
            k1.metric("Cleaned Rows", f"{len(active_clean_df):,}", delta=len(active_clean_df) - len(df))
            k2.metric(
                "Cleaned Columns",
                f"{len(active_clean_df.columns):,}",
                delta=len(active_clean_df.columns) - len(df.columns),
            )
            k3.metric("Remaining Missing", f"{int(active_clean_df.isna().sum().sum()):,}")
            st.dataframe(active_clean_df.head(int(preview_rows)), use_container_width=True)
            base_name = Path(uploaded_file.name).stem
            st.download_button(
                "Download cleaned CSV",
                data=active_clean_df.to_csv(index=False).encode("utf-8"),
                file_name=f"cleaned_{base_name}.csv",
                mime="text/csv",
            )
with tab_charts:
    st.subheader("Exploratory Charts")
    if not charts_available or plt is None:
        st.error("Charts module failed to import.")
        if charts_import_error is not None:
            st.exception(charts_import_error)
    else:
        with st.expander("Direct Matplotlib Sanity Plot", expanded=False):
            test_fig, test_ax = plt.subplots(figsize=(6, 2.5))
            test_ax.plot([1, 2, 3], [4, 2, 5])
            test_ax.set_title("Direct Matplotlib Test")
            st.pyplot(test_fig, clear_figure=True)
            plt.close(test_fig)
        chart_df = st.session_state.get("clean_df")
        if chart_df is None:
            chart_df = df
            source_label = "Raw uploaded dataset"
        else:
            source_label = "Cleaned dataset"
        st.caption(f"Plotting from: {source_label} ({len(chart_df):,} rows)")
        numeric_cols = chart_df.select_dtypes(include="number").columns.tolist()
        all_cols = chart_df.columns.tolist()
        chart_type = st.selectbox(
            "Chart type",
            ["Histogram", "Top Categories (Bar)", "Scatter Plot", "Correlation Heatmap"],
            key="chart_type_select",
        )
        fig = None
        try:
            if chart_type == "Histogram":
                if not numeric_cols:
                    st.info("No numeric columns available for a histogram.")
                else:
                    col = st.selectbox("Numeric column", numeric_cols, key="hist_col")
                    bins = st.number_input(
                        "Bins", min_value=5, max_value=60, value=20, step=5, key="hist_bins"
                    )
                    fig = make_histogram(chart_df, col, bins=int(bins))
            elif chart_type == "Top Categories (Bar)":
                if not all_cols:
                    st.info("No columns available.")
                else:
                    col = st.selectbox("Column", all_cols, key="bar_col")
                    top_n = st.number_input(
                        "Top N", min_value=3, max_value=25, value=10, step=1, key="bar_top_n"
                    )
                    fig = make_bar_chart(chart_df, col, top_n=int(top_n))
            elif chart_type == "Scatter Plot":
                if len(numeric_cols) < 2:
                    st.info("Need at least two numeric columns for a scatter plot.")
                else:
                    x_col = st.selectbox("X axis", numeric_cols, index=0, key="scatter_x")
                    y_col = st.selectbox(
                        "Y axis", numeric_cols, index=min(1, len(numeric_cols) - 1), key="scatter_y"
                    )
                    fig = make_scatter(chart_df, x_col, y_col)
            elif chart_type == "Correlation Heatmap":
                fig = make_correlation_heatmap(chart_df)
                if fig is None:
                    st.info("Need at least two numeric columns for a correlation heatmap.")
        except Exception as exc:
            st.error("Chart builder raised an error:")
            st.exception(exc)
        if fig is not None:
            st.pyplot(fig, clear_figure=True)
            plt.close(fig)
        else:
            st.warning("`fig` is `None` — check the chart function return value or dataset values.")
with tab_llm:
    st.subheader("Gemini API Connection & Schema-Aware Test")
    if not gemini_available or generate_text is None or get_gemini_api_key is None:
        st.error("Failed to import `services.gemini_client`.")
        if gemini_import_error is not None:
            st.exception(gemini_import_error)
    else:
        key_present = bool(get_gemini_api_key())
        st.write(f"`GEMINI_API_KEY` detected: **{'Yes' if key_present else 'No'}**")
        model_name = st.text_input("Model", value="gemini-3.5-flash-lite", key="gemini_model_v2")
        include_schema = st.checkbox("Include SQLite schema in prompt", value=True, key="gemini_schema")
        prompt = st.text_area(
            "Prompt",
            value="List 3 useful SQL questions I can ask on this table.",
            height=110,
            key="gemini_prompt",
        )
        if st.button("Send to Gemini", type="primary", key="gemini_send"):
            schema_for_prompt = st.session_state.get("db_schema_text", schema_text)
            full_prompt = (
                f"Schema:\n{schema_for_prompt}\n\nQuestion:\n{prompt}"
                if include_schema and schema_for_prompt
                else prompt
            )
            with st.spinner("Calling Gemini..."):
                result = generate_text(
                    prompt=full_prompt,
                    model=model_name,
                    system_instruction="You are a concise data analyst assistant.",
                )
            if result.get("ok"):
                text = (result.get("text") or "").strip()
                if text:
                    st.success("Response received")
                    st.markdown(text)
                else:
                    st.warning("Gemini returned an empty response.")
            else:
                st.error(result.get("error") or "Unknown Gemini error.")
