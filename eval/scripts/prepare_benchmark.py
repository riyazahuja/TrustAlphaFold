#!/usr/bin/env python3
"""Write the curated 30-target CASP14 benchmark table."""

from __future__ import annotations

import csv
from pathlib import Path


TARGETS = [
    # target_id, category, group, pdb_id, chain, target_len, domain segments
    ("T1024-D1", "TBM-easy", "core", "6t1z", "A", 408, "2-194"),
    ("T1024-D2", "TBM-easy", "core", "6t1z", "A", 408, "203-406"),
    ("T1025-D1", "TBM-easy", "core", "6uv6", "A", 268, "12-268"),
    ("T1026-D1", "TBM-hard", "core", "6s44", "A", 172, "27-172"),
    ("T1029-D1", "FM", "core", "6uf2", "A", 125, "1-125"),
    ("T1030-D1", "TBM-hard", "core", "6poo", "A", 273, "1-154"),
    ("T1030-D2", "TBM-hard", "core", "6poo", "A", 273, "155-273"),
    ("T1031-D1", "FM", "core", "6vr4", "A", 95, "1-95"),
    ("T1032-D1", "TBM-hard", "core", "6n64", "C", 284, "100-269"),
    ("T1033-D1", "FM", "core", "6vr4", "A", 100, "1-100"),
    ("T1035-D1", "FM/TBM", "core", "6vr4", "A", 102, "1-102"),
    ("T1038-D1", "FM", "core", "6ya2", "A", 199, "9-122"),
    ("T1038-D2", "FM/TBM", "core", "6ya2", "A", 199, "123-198"),
    ("T1039-D1", "FM", "core", "6vr4", "A", 161, "1-161"),
    ("T1040-D1", "FM", "core", "6vr4", "A", 130, "1-130"),
    ("T1041-D1", "FM", "core", "6vr4", "A", 242, "1-242"),
    ("T1043-D1", "FM", "core", "6vr4", "A", 148, "1-148"),
    ("T1046s1-D1", "FM/TBM", "core", "6px4", "R", 74, "1-72"),
    ("T1046s2-D1", "TBM-hard", "core", "6px4", "T", 142, "2-142"),
    ("T1049-D1", "FM", "core", "6y4f", "A", 141, "1-134"),
    ("T1056-D1", "TBM-hard", "core", "6yj1", "A", 186, "13-181"),
    ("T1064-D1", "FM", "core", "7jtl", "A", 106, "3-47;60-106"),
    ("T1082-D1", "FM/TBM", "core", "6x6o", "A", 97, "23-97"),
    ("T1099-D1", "TBM-hard", "core", "6ygh", "A", 262, "11-188"),
    ("T1027-D1", "FM", "extended", "7d2o", "A", 168, "8-18;34-81;95-134"),
    ("T1036s1-D1", "TBM-easy", "extended", "6vn1", "A", 622, "1-621"),
    ("T1037-D1", "FM", "extended", "6vr4", "A", 404, "1-404"),
    ("T1042-D1", "FM", "extended", "6vr4", "A", 289, "1-276"),
    ("T1030-D0", "MultiDom", "extended", "6poo", "A", 273, "1-273"),
    ("T1038-D0", "MultiDom", "extended", "6ya2", "A", 199, "9-198"),
]


def casp_target_id(target_id: str) -> str:
    return target_id.split("-D", 1)[0]


def segment_length(segments: str) -> int:
    total = 0
    for item in segments.split(";"):
        start, end = [int(x) for x in item.split("-")]
        total += end - start + 1
    return total


def main() -> None:
    out_path = Path("benchmark/benchmark_candidates30.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for target_id, category, group, pdb_id, chain_id, target_len, segments in TARGETS:
        root = casp_target_id(target_id)
        rows.append(
            {
                "target_id": target_id,
                "casp_target_id": root,
                "casp_category": category,
                "benchmark_group": group,
                "pdb_id": pdb_id,
                "chain_id": chain_id,
                "target_length": target_len,
                "domain_segments": segments,
                "domain_length": segment_length(segments),
                "target_sequence_path": f"data/target_sequences/{root}.fasta",
                "reference_pdb_path": f"data/reference_pdbs/processed/{target_id}_ref.pdb",
                "sequence_fasta_path": f"data/fasta/{target_id}.fasta",
                "notes": "Segments are CASP14 target residue coordinates.",
            }
        )

    fieldnames = list(rows[0].keys())
    with out_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {out_path} with {len(rows)} targets")


if __name__ == "__main__":
    main()
