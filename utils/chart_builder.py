from __future__ import annotations
import matplotlib.pyplot as plt
import pandas as pd
def make_histogram(df: pd.DataFrame, column: str, bins: int = 20):
    fig, ax = plt.subplots(figsize=(8, 4))
    series = pd.to_numeric(df[column], errors="coerce").dropna()
    ax.hist(series, bins=bins, edgecolor="black", alpha=0.8)
    ax.set_title(f"Distribution of {column}")
    ax.set_xlabel(column)
    ax.set_ylabel("Count")
    fig.tight_layout()
    return fig
def make_bar_chart(df: pd.DataFrame, column: str, top_n: int = 10):
    fig, ax = plt.subplots(figsize=(8, 4))
    counts = df[column].astype(str).value_counts().head(top_n)
    ax.bar(counts.index, counts.values)
    ax.set_title(f"Top {top_n} Values in {column}")
    ax.set_xlabel(column)
    ax.set_ylabel("Count")
    ax.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    return fig
def make_scatter(df: pd.DataFrame, x_col: str, y_col: str):
    fig, ax = plt.subplots(figsize=(8, 4))
    x = pd.to_numeric(df[x_col], errors="coerce")
    y = pd.to_numeric(df[y_col], errors="coerce")
    ax.scatter(x, y, alpha=0.7)
    ax.set_title(f"{y_col} vs {x_col}")
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    fig.tight_layout()
    return fig
def make_correlation_heatmap(df: pd.DataFrame):
    num_df = df.select_dtypes(include="number")
    if num_df.shape[1] < 2:
        return None
    corr = num_df.corr(numeric_only=True)
    fig, ax = plt.subplots(figsize=(7, 5))
    im = ax.imshow(corr.values, aspect="auto")
    ax.set_xticks(range(len(corr.columns)))
    ax.set_yticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=35, ha="right")
    ax.set_yticklabels(corr.columns)
    ax.set_title("Correlation Matrix")
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    return fig
