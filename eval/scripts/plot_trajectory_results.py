#!/usr/bin/env python3
"""Plot trajectory-aware evaluation summaries."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pandas.errors import EmptyDataError
from scipy import stats


TABLE_DIR = Path("eval/tables")
FIG_DIR = Path("eval/figures")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table-dir", type=Path, default=TABLE_DIR)
    parser.add_argument("--fig-dir", type=Path, default=FIG_DIR)
    return parser.parse_args()


def savefig(fig_dir: Path, name: str) -> None:
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(fig_dir / name, dpi=220)
    plt.close()
    print(f"Wrote {fig_dir / name}")


def read_table(table_dir: Path, name: str) -> pd.DataFrame:
    path = table_dir / name
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except EmptyDataError:
        return pd.DataFrame()


def plot_recycle_metric(fig_dir: Path, df: pd.DataFrame, metric: str, ylabel: str, filename: str) -> None:
    recycles = df[df["snapshot_type"].eq("recycle") & df["status"].eq("ok")].copy()
    if recycles.empty or metric not in recycles:
        return
    plt.figure(figsize=(7, 4.5))
    for target_id, sub in recycles.groupby("target_id"):
        best_rank = sub[sub["rank"].eq(1)].sort_values("recycle_index")
        if best_rank.empty:
            continue
        plt.plot(best_rank["recycle_index"], best_rank[metric], marker="o", linewidth=1.2, alpha=0.75, label=target_id)
    plt.xlabel("Recycle Index")
    plt.ylabel(ylabel)
    plt.title(f"Rank-1 {ylabel} Across Recycles")
    if recycles["target_id"].nunique() <= 8:
        plt.legend(fontsize=7, ncols=2)
    savefig(fig_dir, filename)


def plot_ranking_gap(fig_dir: Path, ranking: pd.DataFrame) -> None:
    if ranking.empty:
        return
    ordered = ranking.sort_values("rank1_tm_gap", ascending=False)
    plt.figure(figsize=(8, 4.8))
    colors = ["#9c3b3b" if flag else "#2f6f4e" for flag in ordered["ranking_failed"]]
    plt.bar(ordered["target_id"], ordered["rank1_tm_gap"], color=colors)
    plt.xticks(rotation=75, ha="right", fontsize=8)
    plt.ylabel("Best-of-5 TM minus Rank-1 TM")
    plt.title("Confidence Ranking Gap")
    savefig(fig_dir, "fig6_rank1_vs_bestof5_gap.png")


def plot_local_error(fig_dir: Path, local: pd.DataFrame) -> None:
    if local.empty:
        return
    final = local[local["snapshot_type"].eq("final")].copy()
    if final.empty:
        return
    if len(final) > 50000:
        final = final.sample(50000, random_state=0)
    plt.figure(figsize=(6.5, 4.5))
    plt.scatter(final["plddt"], final["ca_error_angstrom"], s=5, alpha=0.15, color="#3c6e8f")
    plt.xlabel("Residue pLDDT")
    plt.ylabel("C-alpha Error After Superposition (Angstrom)")
    if len(final) >= 3:
        rho, p = stats.spearmanr(final["plddt"], final["ca_error_angstrom"], nan_policy="omit")
        plt.title(f"Local Confidence vs Error (rho={rho:.2f}, p={p:.2g})")
    else:
        plt.title("Local Confidence vs Error")
    savefig(fig_dir, "fig7_plddt_vs_ca_error.png")

    bins = [0, 50, 70, 90, 100]
    final["plddt_bin"] = pd.cut(final["plddt"], bins=bins, include_lowest=True)
    binned = final.groupby("plddt_bin", observed=False)["ca_error_angstrom"].median().reset_index()
    plt.figure(figsize=(6, 4))
    plt.bar([str(x) for x in binned["plddt_bin"]], binned["ca_error_angstrom"], color="#7158a6")
    plt.xlabel("pLDDT Bin")
    plt.ylabel("Median C-alpha Error (Angstrom)")
    plt.title("Binned Local Error")
    savefig(fig_dir, "fig8_binned_plddt_error.png")


def plot_msa_relationships(fig_dir: Path, msa: pd.DataFrame, ranking: pd.DataFrame) -> None:
    if msa.empty or ranking.empty:
        return
    merged = msa.merge(ranking, on="target_id", how="inner")
    if merged.empty:
        return
    plt.figure(figsize=(6.5, 4.5))
    plt.scatter(merged["mean_msa_depth_per_position"], merged["rank1_tm_score"], s=45, color="#c46a2b", alpha=0.85)
    plt.xscale("log")
    plt.xlabel("Mean MSA Depth Per Position")
    plt.ylabel("Rank-1 TM-score")
    if len(merged) >= 3:
        rho, p = stats.spearmanr(merged["mean_msa_depth_per_position"], merged["rank1_tm_score"], nan_policy="omit")
        plt.title(f"MSA Depth vs Accuracy (rho={rho:.2f}, p={p:.2g})")
    else:
        plt.title("MSA Depth vs Accuracy")
    savefig(fig_dir, "fig9_msa_depth_vs_accuracy.png")


def plot_convergence(fig_dir: Path, convergence: pd.DataFrame) -> None:
    if convergence.empty:
        return
    plt.figure(figsize=(6.5, 4.5))
    grouped = convergence.groupby("to_recycle")["mean_ca_displacement"].median().reset_index()
    plt.plot(grouped["to_recycle"], grouped["mean_ca_displacement"], marker="o", color="#2f6f4e")
    plt.xlabel("Recycle Step")
    plt.ylabel("Median Mean C-alpha Displacement")
    plt.title("Structural Change Between Recycles")
    savefig(fig_dir, "fig10_recycle_convergence.png")


def plot_runtime(fig_dir: Path, runtime: pd.DataFrame) -> None:
    if runtime.empty:
        return
    runtime = runtime.copy()
    runtime = runtime[pd.notna(runtime["wall_runtime_seconds"])]
    if runtime.empty:
        return

    plt.figure(figsize=(6.5, 4.5))
    plt.scatter(runtime["sequence_length"], runtime["wall_runtime_seconds"], s=45, color="#7b5b3f", alpha=0.85)
    plt.xlabel("Sequence Length")
    plt.ylabel("Wall Runtime (seconds)")
    if len(runtime) >= 3:
        rho, p = stats.spearmanr(runtime["sequence_length"], runtime["wall_runtime_seconds"], nan_policy="omit")
        plt.title(f"Length vs Runtime (rho={rho:.2f}, p={p:.2g})")
    else:
        plt.title("Length vs Runtime")
    savefig(fig_dir, "fig15_length_vs_runtime.png")

    usable = runtime[pd.notna(runtime["num_msa_sequences"]) & (runtime["num_msa_sequences"] > 0)]
    if usable.empty:
        return
    plt.figure(figsize=(6.5, 4.5))
    plt.scatter(usable["num_msa_sequences"], usable["wall_runtime_seconds"], s=45, color="#3f6d78", alpha=0.85)
    plt.xscale("log")
    plt.xlabel("MSA Sequences")
    plt.ylabel("Wall Runtime (seconds)")
    if len(usable) >= 3:
        rho, p = stats.spearmanr(usable["num_msa_sequences"], usable["wall_runtime_seconds"], nan_policy="omit")
        plt.title(f"MSA Depth vs Runtime (rho={rho:.2f}, p={p:.2g})")
    else:
        plt.title("MSA Depth vs Runtime")
    savefig(fig_dir, "fig16_msa_depth_vs_runtime.png")


def main() -> None:
    args = parse_args()
    trajectory = read_table(args.table_dir, "trajectory_results.csv")
    ranking = read_table(args.table_dir, "model_ranking_results.csv")
    local = read_table(args.table_dir, "local_error_by_residue.csv")
    msa = read_table(args.table_dir, "msa_metrics.csv")
    convergence = read_table(args.table_dir, "convergence_metrics.csv")
    runtime = read_table(args.table_dir, "runtime_metrics.csv")

    if trajectory.empty:
        raise RuntimeError("No trajectory_results.csv table to plot")
    plot_recycle_metric(args.fig_dir, trajectory, "tm_score", "TM-score", "fig11_recycle_tm_score.png")
    plot_recycle_metric(args.fig_dir, trajectory, "rmsd", "RMSD (Angstrom)", "fig12_recycle_rmsd.png")
    plot_recycle_metric(args.fig_dir, trajectory, "mean_plddt", "Mean pLDDT", "fig13_recycle_plddt.png")
    plot_recycle_metric(args.fig_dir, trajectory, "mean_pae", "Mean PAE", "fig14_recycle_pae.png")
    plot_ranking_gap(args.fig_dir, ranking)
    plot_local_error(args.fig_dir, local)
    plot_msa_relationships(args.fig_dir, msa, ranking)
    plot_convergence(args.fig_dir, convergence)
    plot_runtime(args.fig_dir, runtime)


if __name__ == "__main__":
    main()
