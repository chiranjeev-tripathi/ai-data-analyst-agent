from __future__ import annotations
import streamlit as st
CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1360px;
    }
    .hero-card {
        background: linear-gradient(135deg, #ffffff 0%, #f1f5f9 100%);
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 1.15rem 1.4rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .hero-title {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .hero-sub {
        color: #475569;
        font-size: 0.9rem;
        margin: 0.25rem 0 0.7rem 0;
    }
    .pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
    }
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.24rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        border: 1px solid #cbd5e1;
        background: #ffffff;
        color: #1e293b;
    }
    .pill-ok {
        background: #eef2ff;
        border-color: #c7d2fe;
        color: #3730a3;
    }
    .pill-warn {
        background: #fef2f2;
        border-color: #fecaca;
        color: #991b1b;
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.75rem;
        margin-bottom: 1rem;
    }
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-top: 3px solid #4f46e5;
        border-radius: 12px;
        padding: 0.85rem 1rem;
    }
    .kpi-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748b;
        font-weight: 600;
    }
    .kpi-value {
        font-size: 1.45rem;
        font-weight: 700;
        color: #0f172a;
        margin-top: 0.15rem;
    }
    .answer-box {
        background: #f8fafc;
        border-left: 4px solid #4f46e5;
        border-top: 1px solid #e2e8f0;
        border-right: 1px solid #e2e8f0;
        border-bottom: 1px solid #e2e8f0;
        border-radius: 0 10px 10px 0;
        padding: 0.9rem 1.1rem;
        margin: 0.6rem 0 1rem 0;
        color: #0f172a;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.35rem;
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 0.25rem;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 0.5rem 0.9rem;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #eef2ff !important;
        color: #3730a3 !important;
    }
    textarea[aria-label*="SQL Query"] {
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace !important;
        font-size: 0.88rem !important;
        line-height: 1.45 !important;
    }
    @media (max-width: 900px) {
        .kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
</style>
"""
def apply_theme() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
def render_hero(
    dataset_name: str | None,
    key_ok: bool,
    db_synced: bool,
    model_name: str = "gemini-3.5-flash-lite",
) -> None:
    ds_pill = (
        f'<span class="pill">Dataset: {dataset_name}</span>'
        if dataset_name
        else '<span class="pill">No dataset loaded</span>'
    )
    key_pill = (
        '<span class="pill pill-ok">Gemini Key: Ready</span>'
        if key_ok
        else '<span class="pill pill-warn">Gemini Key: Missing</span>'
    )
    db_pill = (
        '<span class="pill pill-ok">SQLite: Synced</span>'
        if db_synced
        else '<span class="pill">SQLite: Pending</span>'
    )
    model_pill = f'<span class="pill">Model: {model_name}</span>'
    st.markdown(
        f"""
        <div class="hero-card">
            <div class="hero-title">AI Data Analyst Agent</div>
            <div class="hero-sub">Upload CSV/Excel files, clean data, explore distributions, and run read-only Text-to-SQL with retry &amp; grounded synthesis.</div>
            <div class="pill-row">{ds_pill}{db_pill}{key_pill}{model_pill}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
def render_kpis(rows: int, cols: int, missing: int, duplicates: int) -> None:
    st.markdown(
        f"""
        <div class="kpi-grid">
            <div class="kpi-card"><div class="kpi-label">Rows</div><div class="kpi-value">{rows:,}</div></div>
            <div class="kpi-card"><div class="kpi-label">Columns</div><div class="kpi-value">{cols:,}</div></div>
            <div class="kpi-card"><div class="kpi-label">Missing Cells</div><div class="kpi-value">{missing:,}</div></div>
            <div class="kpi-card"><div class="kpi-label">Duplicate Rows</div><div class="kpi-value">{duplicates:,}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
