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
from pathlib import Path

import numpy as np
import pandas as pd


BENCHMARK = Path("benchmark/benchmark_candidates30.csv")
RUNS_ROOT = Path("runs/outputs")
RESULTS = Path("eval/results_master.csv")
USALIGN = os.environ.get("USALIGN") or ("tools/USalign" if Path("tools/USalign").exists() else shutil.which("USalign") or "USalign")


def find_rank1_files(target_id: str) -> tuple[str | None, str | None]:
    patterns = [
        f"{RUNS_ROOT}/gpu*/**/*{target_id}*unrelaxed*rank_001*.pdb",
        f"{RUNS_ROOT}/gpu*/**/*{target_id}*relaxed*rank_001*.pdb",
    ]
    pdb_hits: list[str] = []
    for pattern in patterns:
        pdb_hits.extend(glob.glob(pattern, recursive=True))
    json_hits = glob.glob(f"{RUNS_ROOT}/gpu*/**/*{target_id}*scores*rank_001*.json", recursive=True)
    if not json_hits:
        json_hits = glob.glob(f"{RUNS_ROOT}/gpu*/**/*{target_id}*rank_001*.json", recursive=True)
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


def main() -> None:
    df = pd.read_csv(BENCHMARK)
    rows = []
    for _, record in df.iterrows():
        target_id = record["target_id"]
        pred, scores = find_rank1_files(target_id)
        out = record.to_dict()
        out.update({"prediction_file": pred, "scores_json": scores, "status": "ok"})
        out.update(parse_scores(scores))

        if pred is None:
            out.update({"status": "missing_prediction", "tm_score_refnorm": math.nan, "aligned_len": math.nan, "rmsd": math.nan})
        elif not Path(record["reference_pdb_path"]).exists():
            out.update({"status": "missing_reference", "tm_score_refnorm": math.nan, "aligned_len": math.nan, "rmsd": math.nan})
        else:
            try:
                out.update(run_usalign(pred, record["reference_pdb_path"]))
            except Exception as exc:
                out.update({"status": f"usalign_failed:{exc}", "tm_score_refnorm": math.nan, "aligned_len": math.nan, "rmsd": math.nan})
        rows.append(out)
        print(f"{target_id}: {out['status']} TM={out.get('tm_score_refnorm')}")

    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(RESULTS, index=False)
    print(f"Wrote {RESULTS} with {len(rows)} rows")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
