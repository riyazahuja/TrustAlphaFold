#!/usr/bin/env python3
"""Make summary figures and tables from eval/results_master.csv."""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


RESULTS = Path("eval/results_master.csv")
FIG_DIR = Path("eval/figures")
TABLE_DIR = Path("eval/tables")


def clean_df() -> pd.DataFrame:
    df = pd.read_csv(RESULTS)
    return df[df["status"].eq("ok")].copy()


def savefig(name: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(FIG_DIR / name, dpi=220)
    plt.close()
    print(f"Wrote {FIG_DIR / name}")


def plot_composition(df_all: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    df_all.groupby(["benchmark_group", "casp_category"]).size().unstack(fill_value=0).plot(kind="bar", ax=axes[0])
    axes[0].set_xlabel("")
    axes[0].set_ylabel("Targets")
    axes[0].set_title("Benchmark Composition")
    axes[0].legend(title="Category", fontsize=8)
    axes[1].hist(df_all["domain_length"], bins=10, color="#4d7ea8", edgecolor="white")
    axes[1].set_xlabel("CASP Domain Length")
    axes[1].set_ylabel("Targets")
    axes[1].set_title("Target Lengths")
    savefig("fig1_benchmark_composition.png")


def plot_overall(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].hist(df["tm_score_refnorm"].dropna(), bins=np.linspace(0, 1, 16), color="#2f6f4e", edgecolor="white")
    axes[0].axvline(0.5, color="#9c3b3b", linestyle="--", linewidth=1)
    axes[0].set_xlabel("Reference-normalized TM-score")
    axes[0].set_ylabel("Targets")
    axes[0].set_title("Fold Similarity")
    axes[1].hist(df["rmsd"].dropna(), bins=12, color="#7158a6", edgecolor="white")
    axes[1].set_xlabel("RMSD (Angstrom)")
    axes[1].set_ylabel("Targets")
    axes[1].set_title("Backbone Deviation")
    savefig("fig2_overall_accuracy.png")


def plot_by_category(df: pd.DataFrame) -> None:
    order = ["TBM-easy", "TBM-hard", "FM/TBM", "FM", "MultiDom"]
    groups = [g for g in order if g in set(df["casp_category"])]
    data = [df[df["casp_category"].eq(g)]["tm_score_refnorm"].dropna() for g in groups]
    plt.figure(figsize=(9, 4.5))
    plt.boxplot(data, tick_labels=groups, patch_artist=True)
    for i, g in enumerate(groups, start=1):
        vals = df[df["casp_category"].eq(g)]["tm_score_refnorm"].dropna()
        plt.scatter(np.full(len(vals), i), vals, s=28, alpha=0.75)
    plt.axhline(0.5, color="#9c3b3b", linestyle="--", linewidth=1)
    plt.ylabel("Reference-normalized TM-score")
    plt.xlabel("CASP14 Category")
    plt.title("Accuracy By Difficulty Category")
    savefig("fig3_accuracy_by_category.png")


def plot_length(df: pd.DataFrame) -> None:
    plt.figure(figsize=(6.5, 4.5))
    colors = {"core": "#2f6f4e", "extended": "#c46a2b"}
    for group, sub in df.groupby("benchmark_group"):
        plt.scatter(sub["domain_length"], sub["tm_score_refnorm"], label=group, s=42, color=colors.get(group), alpha=0.85)
    if len(df) >= 3:
        rho, p = stats.spearmanr(df["domain_length"], df["tm_score_refnorm"], nan_policy="omit")
        plt.title(f"Length vs Accuracy (Spearman rho={rho:.2f}, p={p:.3g})")
    else:
        plt.title("Length vs Accuracy")
    plt.axhline(0.5, color="#9c3b3b", linestyle="--", linewidth=1)
    plt.xlabel("CASP Domain Length")
    plt.ylabel("Reference-normalized TM-score")
    plt.legend(title="Group")
    savefig("fig4_length_vs_accuracy.png")


def plot_confidence(df: pd.DataFrame) -> None:
    plt.figure(figsize=(6.5, 4.5))
    plt.scatter(df["mean_plddt"], df["tm_score_refnorm"], s=42, color="#3c6e8f", alpha=0.85)
    for x in (50, 70, 90):
        plt.axvline(x, color="#777777", linestyle=":", linewidth=1)
    if len(df) >= 3:
        rho, p = stats.spearmanr(df["mean_plddt"], df["tm_score_refnorm"], nan_policy="omit")
        plt.title(f"Confidence vs Accuracy (Spearman rho={rho:.2f}, p={p:.3g})")
    else:
        plt.title("Confidence vs Accuracy")
    plt.xlabel("Mean pLDDT")
    plt.ylabel("Reference-normalized TM-score")
    savefig("fig5_confidence_vs_accuracy.png")


def write_tables(df: pd.DataFrame, df_all: pd.DataFrame) -> None:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    metrics = (
        df.groupby(["benchmark_group", "casp_category"])
        .agg(
            n=("target_id", "count"),
            median_tm=("tm_score_refnorm", "median"),
            mean_tm=("tm_score_refnorm", "mean"),
            median_rmsd=("rmsd", "median"),
            mean_plddt=("mean_plddt", "mean"),
            topology_success_rate=("tm_score_refnorm", lambda s: float((s >= 0.5).mean())),
        )
        .reset_index()
    )
    metrics.to_csv(TABLE_DIR / "aggregate_metrics_by_group_category.csv", index=False)
    df_all.to_csv(TABLE_DIR / "per_target_metrics.csv", index=False)
    print(f"Wrote {TABLE_DIR / 'aggregate_metrics_by_group_category.csv'}")
    print(f"Wrote {TABLE_DIR / 'per_target_metrics.csv'}")


def main() -> None:
    df_all = pd.read_csv(RESULTS)
    df = clean_df()
    plot_composition(df_all)
    if df.empty:
        raise RuntimeError("No successful rows to plot")
    plot_overall(df)
    plot_by_category(df)
    plot_length(df)
    plot_confidence(df)
    write_tables(df, df_all)


if __name__ == "__main__":
    main()
