#!/usr/bin/env python3
"""Create slide-optimized figures from evaluation tables."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "slides" / "img"
OUT.mkdir(parents=True, exist_ok=True)

COLORS = {
    "TBM-easy": "#2f6f4e",
    "TBM-hard": "#3f6d78",
    "FM/TBM": "#c46a2b",
    "FM": "#9c3b3b",
    "MultiDom": "#5b4b8a",
}


def style_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, color="#e6e6e6", linewidth=0.8, zorder=0)
    ax.tick_params(labelsize=12)


def save(fig: plt.Figure, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=220, facecolor="white")
    plt.close(fig)


def plot_msa_depth() -> None:
    results = pd.read_csv(ROOT / "eval" / "results_master.csv")
    msa = pd.read_csv(ROOT / "eval" / "tables" / "msa_metrics.csv")
    df = results.merge(msa, on="target_id", how="inner")
    df["log_neff"] = np.log10(df["msa_neff_approx"].clip(lower=0) + 1)

    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    for category, sub in df.groupby("casp_category"):
        ax.scatter(
            sub["log_neff"],
            sub["tm_score_refnorm"],
            s=62,
            color=COLORS.get(category, "#555555"),
            edgecolor="white",
            linewidth=0.7,
            label=category,
            zorder=3,
        )
    ax.axhline(0.5, color="#6b7280", linestyle="--", linewidth=1.1)
    ax.text(0.04, 0.515, "TM = 0.5 fold threshold", color="#4b5563", fontsize=11)
    for target, xytext in {
        "T1043-D1": (0.20, 0.38),
        "T1025-D1": (3.20, 0.96),
        "T1039-D1": (0.92, 0.86),
    }.items():
        row = df[df["target_id"].eq(target)].iloc[0]
        ax.annotate(
            target,
            xy=(row["log_neff"], row["tm_score_refnorm"]),
            xytext=xytext,
            arrowprops={"arrowstyle": "-", "color": "#374151", "lw": 0.8},
            fontsize=11,
            color="#111827",
        )
    ax.set_xlabel("MSA support: log10(Neff + 1)", fontsize=13)
    ax.set_ylabel("Rank-1 TM-score", fontsize=13)
    ax.set_ylim(0.25, 1.03)
    ax.set_xlim(-0.05, max(df["log_neff"]) + 0.25)
    ax.legend(loc="lower right", frameon=False, fontsize=10, ncol=2)
    style_axes(ax)
    save(fig, "slide_msa_depth_vs_accuracy.png")


def plot_recycle_tm() -> None:
    traj = pd.read_csv(ROOT / "eval" / "tables" / "trajectory_results.csv")
    df = traj[traj["snapshot_type"].eq("recycle")].copy()

    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    for (_, _), sub in df.groupby(["target_id", "model_id"]):
        sub = sub.sort_values("recycle_index")
        ax.plot(
            sub["recycle_index"],
            sub["tm_score"],
            color="#9ca3af",
            linewidth=0.8,
            alpha=0.28,
            zorder=1,
        )
    mean = df.groupby("recycle_index", as_index=False)["tm_score"].mean()
    ax.plot(
        mean["recycle_index"],
        mean["tm_score"],
        color="#c46a2b",
        linewidth=3.1,
        marker="o",
        markersize=6,
        zorder=4,
        label="Mean across all 150 model trajectories",
    )
    ax.annotate(
        "0.705",
        xy=(0, mean.loc[mean["recycle_index"].eq(0), "tm_score"].iloc[0]),
        xytext=(0.10, 0.63),
        fontsize=12,
        arrowprops={"arrowstyle": "-", "color": "#c46a2b", "lw": 1},
        color="#8a3f16",
    )
    ax.annotate(
        "0.769",
        xy=(3, mean.loc[mean["recycle_index"].eq(3), "tm_score"].iloc[0]),
        xytext=(2.25, 0.86),
        fontsize=12,
        arrowprops={"arrowstyle": "-", "color": "#c46a2b", "lw": 1},
        color="#8a3f16",
    )
    ax.set_xlabel("Recycle iteration", fontsize=13)
    ax.set_ylabel("TM-score", fontsize=13)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_ylim(0.25, 1.02)
    ax.legend(loc="lower right", frameon=False, fontsize=11)
    style_axes(ax)
    save(fig, "slide_recycle_tm_dynamics.png")


def plot_ranking_scatter() -> None:
    ranking = pd.read_csv(ROOT / "eval" / "tables" / "model_ranking_results.csv")

    fig, ax = plt.subplots(figsize=(6.4, 4.7))
    for category, sub in ranking.groupby("casp_category"):
        ax.scatter(
            sub["rank1_tm_score"],
            sub["best_tm_score"],
            s=68,
            color=COLORS.get(category, "#555555"),
            edgecolor="white",
            linewidth=0.7,
            alpha=0.92,
            label=category,
            zorder=3,
        )
    ax.plot([0.25, 1.0], [0.25, 1.0], color="#374151", linestyle="--", linewidth=1.2)
    worst = ranking.sort_values("rank1_tm_gap", ascending=False).iloc[0]
    ax.annotate(
        f"max gap {worst['rank1_tm_gap']:.3f}",
        xy=(worst["rank1_tm_score"], worst["best_tm_score"]),
        xytext=(0.39, 0.92),
        arrowprops={"arrowstyle": "->", "color": "#9c3b3b", "lw": 1.1},
        fontsize=12,
        color="#7f1d1d",
    )
    ax.set_xlabel("Top-ranked model TM-score", fontsize=13)
    ax.set_ylabel("Best-of-5 model TM-score", fontsize=13)
    ax.set_xlim(0.28, 1.0)
    ax.set_ylim(0.28, 1.0)
    ax.legend(loc="lower right", frameon=False, fontsize=10, ncol=2)
    style_axes(ax)
    save(fig, "slide_rank1_vs_bestof5.png")


def plot_plddt_binned_error() -> None:
    local = pd.read_csv(ROOT / "eval" / "tables" / "local_error_by_residue.csv")
    bins = [0, 50, 70, 90, 101]
    labels = ["<50", "50-70", "70-90", ">90"]
    local["plddt_bin"] = pd.cut(local["plddt"], bins=bins, labels=labels, right=False)
    grouped = local.groupby("plddt_bin", observed=False)["ca_error_angstrom"].median().reindex(labels)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.bar(labels, grouped.values, color="#6f5aa7", width=0.68, zorder=3)
    for idx, value in enumerate(grouped.values):
        ax.text(idx, value + 0.6, f"{value:.1f}", ha="center", va="bottom", fontsize=12)
    ax.set_title("Pooled over all targets, models, and recycle/final snapshots", fontsize=12, pad=8)
    ax.set_xlabel("pLDDT bin", fontsize=13)
    ax.set_ylabel("Pooled median aligned C-alpha error (A)", fontsize=13)
    ax.set_ylim(0, max(grouped.values) * 1.22)
    ax.text(
        0.02,
        0.94,
        "Includes intermediate states and failures",
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=10.5,
        color="#374151",
    )
    style_axes(ax)
    save(fig, "slide_plddt_binned_error.png")


def main() -> None:
    plot_msa_depth()
    plot_recycle_tm()
    plot_ranking_scatter()
    plot_plddt_binned_error()


if __name__ == "__main__":
    main()
