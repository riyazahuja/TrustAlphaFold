#!/usr/bin/env python3
"""Evaluate ColabFold model/recycle trajectories against references."""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import pickle
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


BENCHMARK = Path("benchmark/benchmark_candidates30.csv")
OUTPUTS_ROOT = Path("runs/trajectory_outputs")
CANONICAL_ROOT = Path("runs/trajectories")
TABLE_DIR = Path("eval/tables")
USALIGN = os.environ.get("USALIGN") or ("tools/USalign" if Path("tools/USalign").exists() else shutil.which("USalign") or "USalign")

AA3_TO_1 = {
    "ALA": "A",
    "ARG": "R",
    "ASN": "N",
    "ASP": "D",
    "CYS": "C",
    "GLN": "Q",
    "GLU": "E",
    "GLY": "G",
    "HIS": "H",
    "ILE": "I",
    "LEU": "L",
    "LYS": "K",
    "MET": "M",
    "PHE": "F",
    "PRO": "P",
    "SER": "S",
    "THR": "T",
    "TRP": "W",
    "TYR": "Y",
    "VAL": "V",
}


@dataclass(frozen=True)
class Snapshot:
    target_id: str
    rank: int
    model_id: int
    seed: int
    snapshot_type: str
    recycle_index: int | None
    pdb_path: Path
    scores_path: Path | None
    pickle_path: Path | None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, default=BENCHMARK)
    parser.add_argument("--outputs-root", type=Path, default=OUTPUTS_ROOT)
    parser.add_argument("--canonical-root", type=Path, default=CANONICAL_ROOT)
    parser.add_argument("--table-dir", type=Path, default=TABLE_DIR)
    parser.add_argument("--jobs", type=int, default=int(os.environ.get("EVAL_JOBS", min(8, os.cpu_count() or 1))))
    parser.add_argument("--write-confidence-npz", action=argparse.BooleanOptionalAction, default=True)
    return parser.parse_args()


def load_benchmark(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def target_from_prefix(prefix: str, target_ids: list[str]) -> str | None:
    for target_id in sorted(target_ids, key=len, reverse=True):
        if prefix == target_id or prefix.endswith(f"_{target_id}") or prefix.endswith(target_id):
            return target_id
    return None


def companion_paths(pdb_path: Path, is_recycle: bool) -> tuple[Path | None, Path | None]:
    name = pdb_path.name
    scores = None if is_recycle else pdb_path.with_name(name.replace("_unrelaxed_", "_scores_").removesuffix(".pdb") + ".json")
    pickle_path = pdb_path.with_name(name.replace("_unrelaxed_", "_all_").removesuffix(".pdb") + ".pickle")
    return (scores if scores and scores.exists() else None, pickle_path if pickle_path.exists() else None)


def discover_snapshots(outputs_root: Path, target_ids: list[str]) -> list[Snapshot]:
    pattern = re.compile(
        r"^(?P<prefix>.+?)_unrelaxed_rank_(?P<rank>\d{3})_alphafold2_ptm_model_(?P<model>\d+)_seed_(?P<seed>\d{3})(?:\.r(?P<recycle>\d+))?\.pdb$"
    )
    snapshots = []
    for pdb_path in sorted(outputs_root.glob("gpu*/*_unrelaxed_rank_*.pdb")):
        match = pattern.match(pdb_path.name)
        if not match:
            continue
        target_id = target_from_prefix(match.group("prefix"), target_ids)
        if target_id is None:
            continue
        recycle = match.group("recycle")
        is_recycle = recycle is not None
        scores_path, pickle_path = companion_paths(pdb_path, is_recycle)
        snapshots.append(
            Snapshot(
                target_id=target_id,
                rank=int(match.group("rank")),
                model_id=int(match.group("model")),
                seed=int(match.group("seed")),
                snapshot_type="recycle" if is_recycle else "final",
                recycle_index=int(recycle) if is_recycle else None,
                pdb_path=pdb_path,
                scores_path=scores_path,
                pickle_path=pickle_path,
            )
        )
    return snapshots


def parse_ca_records(path: Path) -> list[dict[str, Any]]:
    records = []
    seen = set()
    for line in path.read_text(errors="ignore").splitlines():
        if not line.startswith("ATOM"):
            continue
        if line[12:16].strip() != "CA":
            continue
        chain = line[21].strip() or "A"
        resseq = line[22:26].strip()
        icode = line[26].strip()
        key = (chain, resseq, icode)
        if key in seen:
            continue
        seen.add(key)
        records.append(
            {
                "residue_index": int(resseq) if resseq.lstrip("-").isdigit() else len(records) + 1,
                "amino_acid": AA3_TO_1.get(line[17:20].strip(), "X"),
                "coord": np.array(
                    [float(line[30:38]), float(line[38:46]), float(line[46:54])],
                    dtype=float,
                ),
                "plddt": float(line[60:66]) if line[60:66].strip() else math.nan,
            }
        )
    return records


def kabsch_align(mobile: np.ndarray, target: np.ndarray) -> np.ndarray:
    mobile_mean = mobile.mean(axis=0)
    target_mean = target.mean(axis=0)
    mobile_centered = mobile - mobile_mean
    target_centered = target - target_mean
    covariance = mobile_centered.T @ target_centered
    u, _, vt = np.linalg.svd(covariance)
    rotation = vt.T @ u.T
    if np.linalg.det(rotation) < 0:
        vt[-1, :] *= -1
        rotation = vt.T @ u.T
    return mobile_centered @ rotation + target_mean


def local_ca_errors(pred_path: Path, ref_path: Path, plddt: np.ndarray | None) -> list[dict[str, Any]]:
    pred = parse_ca_records(pred_path)
    ref = parse_ca_records(ref_path)
    n = min(len(pred), len(ref))
    if n < 3:
        return []
    pred_coords = np.vstack([item["coord"] for item in pred[:n]])
    ref_coords = np.vstack([item["coord"] for item in ref[:n]])
    aligned = kabsch_align(pred_coords, ref_coords)
    errors = np.linalg.norm(aligned - ref_coords, axis=1)
    rows = []
    for idx in range(n):
        pred_plddt = float(plddt[idx]) if plddt is not None and idx < len(plddt) else pred[idx]["plddt"]
        rows.append(
            {
                "residue_index": pred[idx]["residue_index"],
                "amino_acid": pred[idx]["amino_acid"],
                "plddt": pred_plddt,
                "ca_error_angstrom": float(errors[idx]),
            }
        )
    return rows


def run_usalign(pred: Path, ref: Path) -> dict[str, Any]:
    txt = subprocess.check_output([USALIGN, str(pred), str(ref)], text=True, stderr=subprocess.STDOUT)
    tm_scores = re.findall(r"TM-score=\s*([0-9.]+)", txt)
    match = re.search(r"Aligned length=\s*(\d+),\s*RMSD=\s*([0-9.]+)", txt)
    return {
        "tm_score": float(tm_scores[1]) if len(tm_scores) >= 2 else math.nan,
        "aligned_length": int(match.group(1)) if match else math.nan,
        "rmsd": float(match.group(2)) if match else math.nan,
        "usalign_raw": txt,
    }


def read_json(path: Path | None) -> dict[str, Any]:
    if path is None or not path.exists():
        return {}
    return json.loads(path.read_text())


def read_pickle(path: Path | None) -> Any:
    if path is None or not path.exists():
        return None
    with path.open("rb") as handle:
        return pickle.load(handle)


def as_float_array(value: Any) -> np.ndarray | None:
    if value is None:
        return None
    try:
        arr = np.asarray(value, dtype=float)
    except Exception:
        return None
    return arr if arr.size else None


def extract_pae(value: Any) -> np.ndarray | None:
    if value is None:
        return None
    if isinstance(value, dict):
        for key in ("predicted_aligned_error", "pae"):
            arr = as_float_array(value.get(key))
            if arr is not None:
                return arr
        return None
    return as_float_array(value)


def parse_segment_lengths(value: Any) -> list[int]:
    if not isinstance(value, str) or not value or value == "nan":
        return []
    lengths = []
    for part in value.split(";"):
        match = re.match(r"\s*(\d+)\s*-\s*(\d+)\s*$", part)
        if match:
            start, end = int(match.group(1)), int(match.group(2))
            lengths.append(max(end - start + 1, 0))
    return lengths


def pae_summary(pae: np.ndarray | None, segment_lengths: list[int]) -> dict[str, float]:
    keys = {
        "mean_pae": math.nan,
        "median_pae": math.nan,
        "max_pae": math.nan,
        "pae_std": math.nan,
        "fraction_pairs_pae_lt_5": math.nan,
        "fraction_pairs_pae_lt_10": math.nan,
        "fraction_pairs_pae_gt_20": math.nan,
        "pae_within_domains": math.nan,
        "pae_between_domains": math.nan,
    }
    if pae is None or pae.ndim != 2 or pae.size == 0:
        return keys
    pae = pae.astype(float)
    keys.update(
        {
            "mean_pae": float(np.mean(pae)),
            "median_pae": float(np.median(pae)),
            "max_pae": float(np.max(pae)),
            "pae_std": float(np.std(pae)),
            "fraction_pairs_pae_lt_5": float(np.mean(pae < 5)),
            "fraction_pairs_pae_lt_10": float(np.mean(pae < 10)),
            "fraction_pairs_pae_gt_20": float(np.mean(pae > 20)),
        }
    )
    if len(segment_lengths) > 1 and sum(segment_lengths) <= pae.shape[0]:
        groups = np.full(pae.shape[0], -1, dtype=int)
        offset = 0
        for group_idx, length in enumerate(segment_lengths):
            groups[offset : offset + length] = group_idx
            offset += length
        valid = groups >= 0
        same = groups[:, None] == groups[None, :]
        same &= valid[:, None] & valid[None, :]
        diff = groups[:, None] != groups[None, :]
        diff &= valid[:, None] & valid[None, :]
        if np.any(same):
            keys["pae_within_domains"] = float(np.mean(pae[same]))
        if np.any(diff):
            keys["pae_between_domains"] = float(np.mean(pae[diff]))
    return keys


def confidence(snapshot: Snapshot, seq_len: int, segment_lengths: list[int]) -> tuple[dict[str, Any], np.ndarray | None, np.ndarray | None, dict[str, bool]]:
    scores = read_json(snapshot.scores_path)
    raw = read_pickle(snapshot.pickle_path)
    plddt = None
    pae = None
    meta = {
        "pickle_is_dict": isinstance(raw, dict),
        "has_structure_module": False,
        "has_structure_traj": False,
        "has_sidechains": False,
        "has_final_atom_positions": False,
        "has_predicted_aligned_error": False,
    }
    values: dict[str, Any] = {
        "ptm": math.nan,
        "ranking_confidence": math.nan,
    }

    if isinstance(raw, dict):
        plddt = as_float_array(raw.get("plddt"))
        pae = extract_pae(raw.get("predicted_aligned_error"))
        values["ptm"] = float(raw["ptm"]) if "ptm" in raw else math.nan
        values["ranking_confidence"] = float(raw["ranking_confidence"]) if "ranking_confidence" in raw else math.nan
        structure_module = raw.get("structure_module")
        meta["has_structure_module"] = isinstance(structure_module, dict)
        if isinstance(structure_module, dict):
            meta["has_structure_traj"] = "traj" in structure_module
            meta["has_sidechains"] = "sidechains" in structure_module
            meta["has_final_atom_positions"] = "final_atom_positions" in structure_module
        meta["has_predicted_aligned_error"] = pae is not None

    if plddt is None and "plddt" in scores:
        plddt = as_float_array(scores.get("plddt"))
    if pae is None:
        pae = extract_pae(scores.get("pae"))
    if math.isnan(values["ptm"]) and "ptm" in scores:
        values["ptm"] = float(scores["ptm"])
    if math.isnan(values["ranking_confidence"]):
        values["ranking_confidence"] = values["ptm"] if not math.isnan(values["ptm"]) else math.nan

    if plddt is not None:
        plddt = plddt[:seq_len]
    if pae is not None:
        pae = pae[:seq_len, :seq_len]

    values.update(
        {
            "mean_plddt": float(np.mean(plddt)) if plddt is not None and plddt.size else math.nan,
            "median_plddt": float(np.median(plddt)) if plddt is not None and plddt.size else math.nan,
        }
    )
    values.update(pae_summary(pae, segment_lengths))
    return values, plddt, pae, meta


def write_confidence_npz(path: Path, plddt: np.ndarray | None, pae: np.ndarray | None) -> str | None:
    if plddt is None and pae is None:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {}
    if plddt is not None:
        payload["plddt"] = plddt.astype(np.float32)
    if pae is not None:
        payload["pae"] = pae.astype(np.float32)
    np.savez_compressed(path, **payload)
    return str(path)


def canonicalize(snapshot: Snapshot, canonical_root: Path, plddt: np.ndarray | None, pae: np.ndarray | None, write_npz: bool) -> tuple[str, str | None]:
    model_dir = canonical_root / snapshot.target_id / f"model_{snapshot.model_id}"
    model_dir.mkdir(parents=True, exist_ok=True)
    if snapshot.snapshot_type == "recycle":
        pdb_out = model_dir / f"recycle_{snapshot.recycle_index}.pdb"
        npz_out = model_dir / f"recycle_{snapshot.recycle_index}_confidence.npz"
    else:
        pdb_out = model_dir / "final.pdb"
        npz_out = model_dir / "final_confidence.npz"
    shutil.copy2(snapshot.pdb_path, pdb_out)
    return str(pdb_out), write_confidence_npz(npz_out, plddt, pae) if write_npz else None


def evaluate_snapshot(snapshot: Snapshot, bench: dict[str, Any], canonical_root: Path, write_npz: bool) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    ref_path = Path(str(bench["reference_pdb_path"]))
    seq_len = int(bench["domain_length"])
    segment_lengths = parse_segment_lengths(bench.get("domain_segments"))
    conf, plddt, pae, feasibility = confidence(snapshot, seq_len, segment_lengths)
    canonical_pdb, confidence_npz = canonicalize(snapshot, canonical_root, plddt, pae, write_npz)

    row = dict(bench)
    row.update(
        {
            "model_id": snapshot.model_id,
            "rank": snapshot.rank,
            "seed": snapshot.seed,
            "snapshot_type": snapshot.snapshot_type,
            "recycle_index": snapshot.recycle_index,
            "prediction_file": str(snapshot.pdb_path),
            "scores_json": str(snapshot.scores_path) if snapshot.scores_path else "",
            "pickle_file": str(snapshot.pickle_path) if snapshot.pickle_path else "",
            "canonical_pdb": canonical_pdb,
            "confidence_npz": confidence_npz or "",
            "status": "ok",
        }
    )
    row.update(conf)

    if not ref_path.exists():
        row.update({"status": "missing_reference", "tm_score": math.nan, "aligned_length": math.nan, "rmsd": math.nan})
    else:
        try:
            row.update(run_usalign(snapshot.pdb_path, ref_path))
        except Exception as exc:
            row.update({"status": f"usalign_failed:{exc}", "tm_score": math.nan, "aligned_length": math.nan, "rmsd": math.nan})

    local_rows = []
    if row["status"] == "ok" and ref_path.exists():
        for local in local_ca_errors(snapshot.pdb_path, ref_path, plddt):
            local.update(
                {
                    "target_id": snapshot.target_id,
                    "model_id": snapshot.model_id,
                    "rank": snapshot.rank,
                    "snapshot_type": snapshot.snapshot_type,
                    "recycle_index": snapshot.recycle_index,
                }
            )
            local_rows.append(local)

    feasibility_row = {
        "target_id": snapshot.target_id,
        "model_id": snapshot.model_id,
        "rank": snapshot.rank,
        "snapshot_type": snapshot.snapshot_type,
        "recycle_index": snapshot.recycle_index,
        "pickle_file": str(snapshot.pickle_path) if snapshot.pickle_path else "",
        **feasibility,
    }
    return row, local_rows, feasibility_row


def pairwise_ca_displacement(path_a: str, path_b: str) -> tuple[float, float]:
    a = parse_ca_records(Path(path_a))
    b = parse_ca_records(Path(path_b))
    n = min(len(a), len(b))
    if n < 3:
        return math.nan, math.nan
    coords_a = np.vstack([item["coord"] for item in a[:n]])
    coords_b = np.vstack([item["coord"] for item in b[:n]])
    aligned = kabsch_align(coords_b, coords_a)
    dist = np.linalg.norm(aligned - coords_a, axis=1)
    return float(np.mean(dist)), float(np.max(dist))


def write_ranking_results(df: pd.DataFrame, out_path: Path) -> pd.DataFrame:
    finals = df[df["snapshot_type"].eq("final") & df["status"].eq("ok")].copy()
    rows = []
    for target_id, sub in finals.groupby("target_id"):
        rank1 = sub.sort_values("rank").iloc[0]
        best = sub.sort_values("tm_score", ascending=False).iloc[0]
        rows.append(
            {
                "target_id": target_id,
                "rank1_model_id": int(rank1["model_id"]),
                "rank1_tm_score": float(rank1["tm_score"]),
                "rank1_mean_plddt": float(rank1["mean_plddt"]),
                "best_model_id": int(best["model_id"]),
                "best_rank": int(best["rank"]),
                "best_tm_score": float(best["tm_score"]),
                "rank1_tm_gap": float(best["tm_score"] - rank1["tm_score"]),
                "ranking_failed": bool(int(rank1["model_id"]) != int(best["model_id"])),
                "casp_category": rank1["casp_category"],
                "benchmark_group": rank1["benchmark_group"],
            }
        )
    out = pd.DataFrame(rows)
    out.to_csv(out_path, index=False)
    return out


def write_convergence(df: pd.DataFrame, out_path: Path) -> pd.DataFrame:
    recycles = df[df["snapshot_type"].eq("recycle") & df["status"].eq("ok")].copy()
    rows = []
    for (target_id, model_id), sub in recycles.groupby(["target_id", "model_id"]):
        sub = sub.sort_values("recycle_index")
        prior = None
        for _, current in sub.iterrows():
            if prior is not None:
                mean_disp, max_disp = pairwise_ca_displacement(prior["prediction_file"], current["prediction_file"])
                rows.append(
                    {
                        "target_id": target_id,
                        "model_id": model_id,
                        "from_recycle": int(prior["recycle_index"]),
                        "to_recycle": int(current["recycle_index"]),
                        "delta_tm": float(current["tm_score"] - prior["tm_score"]),
                        "delta_rmsd": float(current["rmsd"] - prior["rmsd"]),
                        "mean_ca_displacement": mean_disp,
                        "max_ca_displacement": max_disp,
                        "change_in_mean_plddt": float(current["mean_plddt"] - prior["mean_plddt"]),
                        "change_in_mean_pae": float(current["mean_pae"] - prior["mean_pae"]) if not pd.isna(current["mean_pae"]) and not pd.isna(prior["mean_pae"]) else math.nan,
                    }
                )
            prior = current
    out = pd.DataFrame(rows)
    out.to_csv(out_path, index=False)
    return out


def read_a3m_records(path: Path) -> list[tuple[str, str]]:
    records = []
    name = ""
    seq_lines = []
    for line in path.read_text(errors="ignore").replace("\x00", "").splitlines():
        if not line:
            continue
        if line.startswith(">"):
            if name:
                records.append((name, "".join(seq_lines)))
            name = line[1:].strip()
            seq_lines = []
        else:
            seq_lines.append(line.strip())
    if name:
        records.append((name, "".join(seq_lines)))
    return records


def aligned_a3m_sequence(seq: str, length: int) -> str:
    aligned = "".join(char for char in seq if not char.islower())
    if len(aligned) < length:
        aligned += "-" * (length - len(aligned))
    return aligned[:length]


def approx_neff(seqs: list[str], threshold: float = 0.8, max_sequences: int = 300) -> float:
    sample = seqs[:max_sequences]
    if not sample:
        return math.nan
    arr = np.asarray([list(seq) for seq in sample])
    weights = []
    for idx in range(len(sample)):
        valid = (arr[idx] != "-") & (arr != "-")
        denom = valid.sum(axis=1)
        matches = ((arr == arr[idx]) & valid).sum(axis=1)
        ident = np.divide(matches, denom, out=np.zeros_like(matches, dtype=float), where=denom > 0)
        weights.append(1.0 / max(float(np.sum(ident >= threshold)), 1.0))
    return float(np.sum(weights) * (len(seqs) / len(sample)))


def find_a3m(target_id: str, roots: list[Path]) -> Path | None:
    hits = []
    for root in roots:
        for path in root.glob("gpu*/*.a3m"):
            if path.stem == target_id or path.stem.endswith(f"_{target_id}"):
                hits.append(path)
    return sorted(hits, key=lambda p: (len(str(p)), str(p)))[0] if hits else None


def write_msa_metrics(benchmark: pd.DataFrame, roots: list[Path], out_path: Path) -> pd.DataFrame:
    rows = []
    for _, record in benchmark.iterrows():
        target_id = record["target_id"]
        a3m = find_a3m(target_id, roots)
        row = {"target_id": target_id, "a3m_file": str(a3m) if a3m else "", "msa_status": "ok" if a3m else "missing_a3m"}
        if not a3m:
            rows.append(row)
            continue
        records = read_a3m_records(a3m)
        if not records:
            row["msa_status"] = "empty_a3m"
            rows.append(row)
            continue
        query = aligned_a3m_sequence(records[0][1], int(record["domain_length"]))
        seqs = [aligned_a3m_sequence(seq, len(query)) for _, seq in records]
        arr = np.asarray([list(seq) for seq in seqs])
        depth = np.sum(arr != "-", axis=0)
        identities = []
        for seq in seqs[1:]:
            valid = np.array([(q != "-" and s != "-") for q, s in zip(query, seq)])
            if np.any(valid):
                matches = np.array([q == s for q, s in zip(query, seq)])
                identities.append(float(np.mean(matches[valid])))
        row.update(
            {
                "num_msa_sequences": len(seqs),
                "mean_msa_depth_per_position": float(np.mean(depth)),
                "median_msa_depth_per_position": float(np.median(depth)),
                "min_msa_depth": int(np.min(depth)),
                "fraction_positions_with_depth_gt_10": float(np.mean(depth > 10)),
                "fraction_positions_with_depth_gt_50": float(np.mean(depth > 50)),
                "fraction_positions_with_depth_gt_100": float(np.mean(depth > 100)),
                "mean_pairwise_identity_to_query": float(np.mean(identities)) if identities else math.nan,
                "msa_neff_approx": approx_neff(seqs),
            }
        )
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(out_path, index=False)
    return out


def write_failure_modes(df: pd.DataFrame, ranking: pd.DataFrame, out_path: Path) -> pd.DataFrame:
    rows = []
    finals = df[df["snapshot_type"].eq("final") & df["rank"].eq(1)].copy()
    recycles = df[df["snapshot_type"].eq("recycle")].copy()
    ranking_by_target = ranking.set_index("target_id") if not ranking.empty else pd.DataFrame()
    for _, final in finals.iterrows():
        target_id = final["target_id"]
        target_recycles = recycles[(recycles["target_id"].eq(target_id)) & (recycles["model_id"].eq(final["model_id"]))]
        target_recycles = target_recycles.sort_values("recycle_index")
        worsened = False
        confidence_up_accuracy_not = False
        if len(target_recycles) >= 2:
            first = target_recycles.iloc[0]
            last = target_recycles.iloc[-1]
            worsened = bool(last["tm_score"] < first["tm_score"])
            confidence_up_accuracy_not = bool(last["mean_plddt"] > first["mean_plddt"] and last["tm_score"] <= first["tm_score"])
        ranking_failed = bool(ranking_by_target.loc[target_id, "ranking_failed"]) if target_id in ranking_by_target.index else False
        rows.append(
            {
                "target_id": target_id,
                "model_id": int(final["model_id"]),
                "low_tm_score": bool(final["tm_score"] < 0.5),
                "low_plddt": bool(final["mean_plddt"] < 70),
                "high_pae": bool(final["mean_pae"] > 15) if not pd.isna(final["mean_pae"]) else False,
                "rank1_not_best": ranking_failed,
                "recycling_worsened_tm": worsened,
                "confidence_increased_without_accuracy_gain": confidence_up_accuracy_not,
                "tm_score": final["tm_score"],
                "mean_plddt": final["mean_plddt"],
                "mean_pae": final["mean_pae"],
                "casp_category": final["casp_category"],
            }
        )
    out = pd.DataFrame(rows)
    out.to_csv(out_path, index=False)
    return out


def write_template_metadata(benchmark: pd.DataFrame, out_path: Path) -> None:
    rows = []
    for target_id in benchmark["target_id"]:
        rows.append(
            {
                "target_id": target_id,
                "template_used_flag": False,
                "num_templates_found": 0,
                "best_template_identity": math.nan,
                "best_template_coverage": math.nan,
                "best_template_evalue": math.nan,
                "notes": "Trajectory run uses no templates.",
            }
        )
    pd.DataFrame(rows).to_csv(out_path, index=False)


def parse_log_timestamp(value: str) -> pd.Timestamp:
    return pd.to_datetime(value, format="%Y-%m-%d %H:%M:%S,%f")


def write_runtime_metrics(benchmark: pd.DataFrame, outputs_root: Path, msa_metrics: pd.DataFrame, out_path: Path) -> pd.DataFrame:
    query_re = re.compile(r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) Query \d+/\d+: (?P<label>\S+) \(length (?P<length>\d+)\)")
    took_re = re.compile(r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) .* took (?P<seconds>[0-9.]+)s \((?P<recycles>\d+) recycles\)")
    done_re = re.compile(r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) Done")
    target_ids = benchmark["target_id"].tolist()
    bench_by_target = benchmark.set_index("target_id")
    msa_by_target = msa_metrics.set_index("target_id") if not msa_metrics.empty else pd.DataFrame()
    rows = []

    for log_path in sorted(outputs_root.glob("gpu*/log.txt")):
        gpu_id = log_path.parent.name.removeprefix("gpu")
        current: dict[str, Any] | None = None
        for line in log_path.read_text(errors="ignore").splitlines():
            query_match = query_re.match(line)
            if query_match:
                if current is not None:
                    current["end_time"] = parse_log_timestamp(query_match.group("ts"))
                    rows.append(current)
                label = query_match.group("label")
                target_id = target_from_prefix(label, target_ids)
                current = {
                    "target_id": target_id or "",
                    "query_label": label,
                    "gpu_id": gpu_id,
                    "sequence_length": int(query_match.group("length")),
                    "start_time": parse_log_timestamp(query_match.group("ts")),
                    "end_time": pd.NaT,
                    "model_count": 0,
                    "num_recycles": math.nan,
                    "model_runtime_sum_seconds": 0.0,
                    "peak_memory_mb": math.nan,
                    "output_dir": str(log_path.parent),
                }
                continue

            took_match = took_re.match(line)
            if took_match and current is not None:
                current["model_count"] += 1
                current["num_recycles"] = max(
                    int(took_match.group("recycles")),
                    int(current["num_recycles"]) if not pd.isna(current["num_recycles"]) else 0,
                )
                current["model_runtime_sum_seconds"] += float(took_match.group("seconds"))
                continue

            done_match = done_re.match(line)
            if done_match and current is not None:
                current["end_time"] = parse_log_timestamp(done_match.group("ts"))
                rows.append(current)
                current = None

        if current is not None:
            rows.append(current)

    for row in rows:
        target_id = row["target_id"]
        if target_id in bench_by_target.index:
            row["domain_length"] = int(bench_by_target.loc[target_id, "domain_length"])
        else:
            row["domain_length"] = math.nan
        if target_id in msa_by_target.index and "num_msa_sequences" in msa_by_target.columns:
            row["num_msa_sequences"] = msa_by_target.loc[target_id, "num_msa_sequences"]
        else:
            row["num_msa_sequences"] = math.nan
        if pd.notna(row["start_time"]) and pd.notna(row["end_time"]):
            row["wall_runtime_seconds"] = float((row["end_time"] - row["start_time"]).total_seconds())
        else:
            row["wall_runtime_seconds"] = math.nan

    out = pd.DataFrame(rows)
    columns = [
        "target_id",
        "query_label",
        "gpu_id",
        "sequence_length",
        "domain_length",
        "num_msa_sequences",
        "num_recycles",
        "model_count",
        "model_runtime_sum_seconds",
        "wall_runtime_seconds",
        "peak_memory_mb",
        "start_time",
        "end_time",
        "output_dir",
    ]
    out = out.reindex(columns=columns)
    out.to_csv(out_path, index=False)
    return out


def main() -> None:
    args = parse_args()
    args.table_dir.mkdir(parents=True, exist_ok=True)
    benchmark = load_benchmark(args.benchmark)
    target_ids = benchmark["target_id"].tolist()
    bench_by_target = {row["target_id"]: row for row in benchmark.to_dict(orient="records")}
    snapshots = discover_snapshots(args.outputs_root, target_ids)
    if not snapshots:
        raise RuntimeError(f"No trajectory snapshots found under {args.outputs_root}")

    rows: list[dict[str, Any] | None] = [None] * len(snapshots)
    local_rows: list[dict[str, Any]] = []
    feasibility_rows: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(args.jobs, 1)) as executor:
        futures = {
            executor.submit(
                evaluate_snapshot,
                snapshot,
                bench_by_target[snapshot.target_id],
                args.canonical_root,
                args.write_confidence_npz,
            ): idx
            for idx, snapshot in enumerate(snapshots)
        }
        for future in as_completed(futures):
            idx = futures[future]
            row, local, feasibility = future.result()
            rows[idx] = row
            local_rows.extend(local)
            feasibility_rows.append(feasibility)
            print(f"{row['target_id']} model_{row['model_id']} {row['snapshot_type']} {row['recycle_index']}: {row['status']} TM={row.get('tm_score')}")

    trajectory = pd.DataFrame([row for row in rows if row is not None])
    trajectory.to_csv(args.table_dir / "trajectory_results.csv", index=False)
    pd.DataFrame(local_rows).to_csv(args.table_dir / "local_error_by_residue.csv", index=False)
    pd.DataFrame(feasibility_rows).to_csv(args.table_dir / "structure_block_feasibility.csv", index=False)
    ranking = write_ranking_results(trajectory, args.table_dir / "model_ranking_results.csv")
    write_convergence(trajectory, args.table_dir / "convergence_metrics.csv")
    msa_metrics = write_msa_metrics(benchmark, [args.outputs_root, Path("runs/outputs")], args.table_dir / "msa_metrics.csv")
    write_failure_modes(trajectory, ranking, args.table_dir / "failure_modes.csv")
    write_template_metadata(benchmark, args.table_dir / "template_metadata.csv")
    write_runtime_metrics(benchmark, args.outputs_root, msa_metrics, args.table_dir / "runtime_metrics.csv")
    print(f"Wrote trajectory evaluation tables to {args.table_dir}")


if __name__ == "__main__":
    main()
