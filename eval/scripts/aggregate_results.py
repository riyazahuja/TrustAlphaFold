#!/usr/bin/env python3
"""Aggregate ColabFold rank-001 predictions and US-align metrics."""

from __future__ import annotations

import csv
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd


BENCHMARK = Path("benchmark/benchmark_candidates30.csv")
RUNS_ROOT = Path("runs/outputs")
RESULTS = Path("eval/results_master.csv")
ASSIGNMENTS = Path("runs/shards/shard_assignments.csv")
USALIGN = os.environ.get("USALIGN") or ("tools/USalign" if Path("tools/USalign").exists() else shutil.which("USalign") or "USalign")


def load_assignment_dirs(path: Path) -> dict[str, Path]:
    if not path.exists():
        return {}
    with path.open(newline="") as handle:
        rows = csv.DictReader(handle)
        if not rows.fieldnames or "output_dir" not in rows.fieldnames:
            return {}
        return {
            row["target_id"]: Path(row["output_dir"])
            for row in rows
            if row.get("target_id") and row.get("output_dir")
        }


def find_rank1_files(target_id: str, runs_root: Path, assignment_dirs: dict[str, Path]) -> tuple[str | None, str | None]:
    search_roots = [assignment_dirs[target_id]] if target_id in assignment_dirs else [runs_root / "gpu*"]
    patterns = []
    for search_root in search_roots:
        patterns.extend(
            [
                f"{search_root}/**/*{target_id}*unrelaxed*rank_001*.pdb",
                f"{search_root}/**/*{target_id}*relaxed*rank_001*.pdb",
            ]
        )
    pdb_hits: list[str] = []
    for pattern in patterns:
        pdb_hits.extend(glob.glob(pattern, recursive=True))
    json_hits: list[str] = []
    for search_root in search_roots:
        json_hits.extend(glob.glob(f"{search_root}/**/*{target_id}*scores*rank_001*.json", recursive=True))
    if not json_hits:
        for search_root in search_roots:
            json_hits.extend(glob.glob(f"{search_root}/**/*{target_id}*rank_001*.json", recursive=True))
    return (sorted(set(pdb_hits))[0] if pdb_hits else None, sorted(set(json_hits))[0] if json_hits else None)


def parse_scores(path: str | None) -> dict[str, float]:
    if not path or not Path(path).exists():
        return {
            "mean_plddt": math.nan,
            "median_plddt": math.nan,
            "mean_pae": math.nan,
            "median_pae": math.nan,
            "max_pae": math.nan,
        }
    obj = json.loads(Path(path).read_text())
    plddt = np.asarray(obj.get("plddt", []), dtype=float)
    pae = np.asarray(obj.get("pae", []), dtype=float) if "pae" in obj else np.asarray([])
    return {
        "mean_plddt": float(np.mean(plddt)) if plddt.size else math.nan,
        "median_plddt": float(np.median(plddt)) if plddt.size else math.nan,
        "mean_pae": float(np.mean(pae)) if pae.size else math.nan,
        "median_pae": float(np.median(pae)) if pae.size else math.nan,
        "max_pae": float(obj.get("max_pae", math.nan)),
    }


def run_usalign(pred: str, ref: str) -> dict[str, float | str]:
    txt = subprocess.check_output([USALIGN, pred, ref], text=True, stderr=subprocess.STDOUT)
    tm_scores = re.findall(r"TM-score=\s*([0-9.]+)", txt)
    tm_ref = float(tm_scores[1]) if len(tm_scores) >= 2 else math.nan
    m = re.search(r"Aligned length=\s*(\d+),\s*RMSD=\s*([0-9.]+)", txt)
    return {
        "tm_score_refnorm": tm_ref,
        "aligned_len": int(m.group(1)) if m else math.nan,
        "rmsd": float(m.group(2)) if m else math.nan,
        "usalign_raw": txt,
    }


def parse_args() -> tuple[Path, Path, Path, Path, int]:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, default=BENCHMARK)
    parser.add_argument("--runs-root", type=Path, default=RUNS_ROOT)
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument("--assignments", type=Path, default=ASSIGNMENTS)
    parser.add_argument(
        "--jobs",
        type=int,
        default=int(os.environ.get("EVAL_JOBS", min(8, os.cpu_count() or 1))),
        help="number of concurrent USalign workers",
    )
    args = parser.parse_args()
    return args.benchmark, args.runs_root, args.results, args.assignments, max(args.jobs, 1)


def evaluate_record(record: dict[str, object], runs_root: Path, assignment_dirs: dict[str, Path]) -> dict[str, object]:
    target_id = str(record["target_id"])
    pred, scores = find_rank1_files(target_id, runs_root, assignment_dirs)
    out = dict(record)
    out.update({"prediction_file": pred, "scores_json": scores, "status": "ok"})
    out.update(parse_scores(scores))

    reference = Path(str(record["reference_pdb_path"]))
    if pred is None:
        out.update({"status": "missing_prediction", "tm_score_refnorm": math.nan, "aligned_len": math.nan, "rmsd": math.nan})
    elif not reference.exists():
        out.update({"status": "missing_reference", "tm_score_refnorm": math.nan, "aligned_len": math.nan, "rmsd": math.nan})
    else:
        try:
            out.update(run_usalign(pred, str(reference)))
        except Exception as exc:
            out.update({"status": f"usalign_failed:{exc}", "tm_score_refnorm": math.nan, "aligned_len": math.nan, "rmsd": math.nan})
    return out


def main() -> None:
    benchmark, runs_root, results, assignments, jobs = parse_args()
    df = pd.read_csv(benchmark)
    records = df.to_dict(orient="records")
    rows: list[dict[str, object] | None] = [None for _ in records]
    assignment_dirs = load_assignment_dirs(assignments)

    with ThreadPoolExecutor(max_workers=jobs) as executor:
        futures = {
            executor.submit(evaluate_record, record, runs_root, assignment_dirs): idx
            for idx, record in enumerate(records)
        }
        for future in as_completed(futures):
            idx = futures[future]
            out = future.result()
            rows[idx] = out
            print(f"{out['target_id']}: {out['status']} TM={out.get('tm_score_refnorm')}")

    results.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([row for row in rows if row is not None]).to_csv(results, index=False)
    print(f"Wrote {results} with {len(records)} rows")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
