#!/usr/bin/env python3
"""Write US-align superposition artifacts for presentation case studies."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pandas as pd


OUT_DIR = Path("eval/case_studies")


def usalign_bin() -> str:
    return shutil.which("USalign") or "USalign"


def main() -> None:
    df = pd.read_csv("eval/results_master.csv")
    cases = {
        "high_accuracy_T1025-D1": "T1025-D1",
        "low_accuracy_T1043-D1": "T1043-D1",
        "long_extended_T1036s1-D1": "T1036s1-D1",
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for label, target_id in cases.items():
        row = df[df["target_id"].eq(target_id)].iloc[0]
        prefix = OUT_DIR / label
        log_path = OUT_DIR / f"{label}_usalign.txt"
        cmd = [
            usalign_bin(),
            row["prediction_file"],
            row["reference_pdb_path"],
            "-o",
            str(prefix),
        ]
        output = subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)
        log_path.write_text(output)
        print(f"Wrote {prefix}.* and {log_path}")


if __name__ == "__main__":
    main()
