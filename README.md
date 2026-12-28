# AI Data Analyst Agent

An end-to-end **Streamlit + Gemini + SQLite** data analysis agent that lets you upload CSV/Excel files, inspect data quality, apply automated cleaning, explore visual distributions, and run **read-only Text-to-SQL** queries with automatic error repair, grounded answer synthesis, and query telemetry.

---

## Key Features

- **Multi-Tab Analytics Workspace (`frontend/app.py`)**
  - **Preview & Summary Statistics:** Instant inspection of numeric and categorical distributions alongside KPI metrics (rows, columns, missing cells, duplicate rows).
  - **Schema & Missing Values:** Column-level data types, missing counts/percentages, and cardinality.
  - **Automated Data Cleaning:** Whitespace trimming, column normalization, date parsing, empty/duplicate row removal, and configurable missing-value strategies with CSV export.
  - **Exploratory Charts:** Histograms, top-category bar charts, scatter plots, and correlation heatmaps.
  - **Gemini LLM Playground:** Schema-aware prompting directly against the active SQLite table.
  - **Text-to-SQL Agent:** Natural-language questions translated into safe SQLite queries, executed with 1-shot self-correction, auto-charted, and summarized from returned rows only.
- **Safety-First SQL Guardrails (`services/sql_agent.py`)**
  - Enforces **read-only `SELECT` / `WITH` queries only** over a SQLite read-only URI (`?mode=ro`).
  - Blocks mutations (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `ATTACH`, `DETACH`, `PRAGMA`, `VACUUM`, `REPLACE`, `TRUNCATE`), SQL comments (`--`, `/*`), multi-statement payloads (`;`), and data-modifying CTEs.
  - Automatically injects a `LIMIT` clause when omitted to prevent runaway result sets.
- **1-Shot Self-Correction & Grounded Synthesis**
  - If SQLite raises a syntax or binder error, `run_sql_with_retry` sends the failing SQL and error message back to Gemini for a single repair attempt.
  - `synthesize_grounded_answer` constrains the LLM to answer strictly from the returned result rows.
  - Tracks multi-turn follow-up context via recent `(question, sql)` history.
- **Observability & Testing**
  - **Query History & Telemetry:** Logs executed SQL, row count, retry status, and latency (ms) with one-click history clearing and CSV export.
  - **Theme Toggle (`frontend/theme.py`):** Switch between **Black / Dark** and **Executive Light** themes from the sidebar.
  - **Automated Tests (`tests/test_sql_agent.py`):** `pytest` coverage for SQL extraction, safety validation, `LIMIT` injection, chart recommendations, and read-only SQLite execution.

---

## Project Structure

```text
ai-data-analyst-agent/
├── .streamlit/
│   └── config.toml           # Default Streamlit theme settings
├── frontend/
│   ├── app.py                # Multi-tab Streamlit application
│   └── theme.py              # Dark/Light CSS, hero status bar, and KPI cards
├── services/
│   ├── gemini_client.py      # Gemini API client (gemini-3.5-flash-lite) with SDK/REST fallback
│   └── sql_agent.py          # Read-only SQL guardrails, retry loop, synthesis, and chart specs
├── utils/
│   ├── data_loader.py        # CSV/Excel ingestion and dataset profiling
│   ├── data_cleaner.py       # Automated cleaning pipeline
│   ├── db_manager.py         # SQLite syncing and schema extraction
│   └── chart_builder.py      # Matplotlib exploratory chart builders
├── tests/
│   └── test_sql_agent.py     # Unit & SQLite read-only execution tests
├── .env.example              # Environment variable template (no secrets)
├── requirements.txt          # Python dependencies
└── README.md
