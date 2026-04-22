#!/usr/bin/env python3
"""Create two balanced FASTA input shards for the allocated GPUs."""

from __future__ import annotations

import csv
import shutil
from pathlib import Path


BENCHMARK = Path("benchmark/benchmark_candidates30.csv")
SHARDS = [Path("runs/shards/gpu0/input"), Path("runs/shards/gpu1/input")]


def read_len(path: Path) -> int:
    return sum(len(line.strip()) for line in path.read_text().splitlines() if not line.startswith(">"))


def main() -> None:
    with BENCHMARK.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    items = []
    for row in rows:
        fasta = Path(row["sequence_fasta_path"])
        items.append((read_len(fasta), row["target_id"], fasta))
    items.sort(reverse=True)

    for shard in SHARDS:
        shard.mkdir(parents=True, exist_ok=True)
        for old in shard.glob("*.fasta"):
            old.unlink()

    totals = [0, 0]
    assignments: list[tuple[str, int, int]] = []
    per_shard_counts = [0, 0]
    for length, target_id, fasta in items:
        shard_idx = 0 if totals[0] <= totals[1] else 1
        per_shard_counts[shard_idx] += 1
        out_name = f"{per_shard_counts[shard_idx]:02d}_{target_id}.fasta"
        shutil.copy2(fasta, SHARDS[shard_idx] / out_name)
        totals[shard_idx] += length
        assignments.append((target_id, length, shard_idx))

    out_path = Path("runs/shards/shard_assignments.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["target_id", "resolved_length", "gpu_shard"])
        writer.writerows(assignments)

    print(f"GPU0 total aa: {totals[0]}")
    print(f"GPU1 total aa: {totals[1]}")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
