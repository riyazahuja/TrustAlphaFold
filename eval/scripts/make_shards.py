#!/usr/bin/env python3
"""Create balanced FASTA input shards for the available GPU workers."""

from __future__ import annotations

import argparse
import csv
import os
import shutil
import subprocess
from pathlib import Path


BENCHMARK = Path("benchmark/benchmark_candidates30.csv")
SHARDS_ROOT = Path("runs/shards")
OUTPUTS_ROOT = Path("runs/outputs")


def read_len(path: Path) -> int:
    return sum(len(line.strip()) for line in path.read_text().splitlines() if not line.startswith(">"))


def detect_gpu_count() -> int:
    visible = os.environ.get("CUDA_VISIBLE_DEVICES", "").strip()
    if visible and visible not in {"-1", "NoDevFiles"}:
        ids = [item.strip() for item in visible.split(",") if item.strip()]
        if ids:
            return len(ids)

    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=index", "--format=csv,noheader"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        return 1

    count = len([line for line in out.splitlines() if line.strip()])
    return max(count, 1)


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be at least 1")
    return parsed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, default=BENCHMARK)
    parser.add_argument("--shards-root", type=Path, default=SHARDS_ROOT)
    parser.add_argument("--outputs-root", type=Path, default=OUTPUTS_ROOT)
    parser.add_argument("--num-shards", type=positive_int, default=None)
    parser.add_argument(
        "--keep-existing",
        action="store_true",
        help="do not clear old shard FASTA files before writing the new split",
    )
    return parser.parse_args()


def clear_shard_fastas(shards_root: Path) -> None:
    for input_dir in shards_root.glob("gpu*/input"):
        for old in input_dir.glob("*.fasta"):
            old.unlink()


def main() -> None:
    args = parse_args()
    num_shards = args.num_shards or detect_gpu_count()
    shards = [args.shards_root / f"gpu{idx}" / "input" for idx in range(num_shards)]

    with args.benchmark.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    items = []
    for row in rows:
        fasta = Path(row["sequence_fasta_path"])
        items.append((read_len(fasta), row["target_id"], fasta))
    items.sort(reverse=True)

    if not args.keep_existing:
        clear_shard_fastas(args.shards_root)

    for shard in shards:
        shard.mkdir(parents=True, exist_ok=True)

    totals = [0 for _ in shards]
    assignments: list[tuple[str, int, int, str, str]] = []
    per_shard_counts = [0 for _ in shards]
    for length, target_id, fasta in items:
        shard_idx = min(range(num_shards), key=lambda idx: (totals[idx], per_shard_counts[idx], idx))
        per_shard_counts[shard_idx] += 1
        out_name = f"{per_shard_counts[shard_idx]:02d}_{target_id}.fasta"
        shard_fasta = shards[shard_idx] / out_name
        output_dir = args.outputs_root / f"gpu{shard_idx}"
        shutil.copy2(fasta, shard_fasta)
        totals[shard_idx] += length
        assignments.append((target_id, length, shard_idx, str(shard_fasta), str(output_dir)))

    out_path = args.shards_root / "shard_assignments.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["target_id", "resolved_length", "gpu_shard", "input_fasta", "output_dir"])
        writer.writerows(assignments)

    for idx, total in enumerate(totals):
        print(f"GPU{idx} targets: {per_shard_counts[idx]} total aa: {total}")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
