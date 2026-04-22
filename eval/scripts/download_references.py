#!/usr/bin/env python3
"""Download CASP target sequences and RCSB mmCIF references."""

from __future__ import annotations

import csv
import html
import re
import sys
import time
import urllib.request
from pathlib import Path


BENCHMARK = Path("benchmark/benchmark_candidates30.csv")
TARGETLIST_URL = "https://predictioncenter.org/casp14/targetlist.cgi"
TARGET_URL = "https://predictioncenter.org/casp14/target.cgi?id={id}&view=all"
RCSB_CIF_URL = "https://files.rcsb.org/download/{pdb}.cif"


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "bio-proj-casp14/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        return response.read().decode("utf-8", errors="replace")


def read_rows() -> list[dict[str, str]]:
    with BENCHMARK.open(newline="") as handle:
        return list(csv.DictReader(handle))


def target_page_ids() -> dict[str, str]:
    text = fetch_text(TARGETLIST_URL)
    text = html.unescape(text)
    pairs = re.findall(r'target\.cgi\?id=(\d+)&view=all[^>]*>\s*([A-Z]\d+[a-z0-9]*)\s*<', text)
    mapping = {target: page_id for page_id, target in pairs}
    if not mapping:
        raise RuntimeError("Could not parse CASP14 target links")
    return mapping


def parse_sequence(target: str, page: str) -> str:
    page = html.unescape(page).replace("\n", " ")
    match = re.search(rf">{re.escape(target)}\s+[^|]*\|\s*([A-Z]+)", page)
    if not match:
        raise RuntimeError(f"Could not parse sequence for {target}")
    return match.group(1)


def write_fasta(path: Path, name: str, seq: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    wrapped = "\n".join(seq[i : i + 80] for i in range(0, len(seq), 80))
    path.write_text(f">{name}\n{wrapped}\n")


def download_binary(url: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    req = urllib.request.Request(url, headers={"User-Agent": "bio-proj-casp14/1.0"})
    with urllib.request.urlopen(req, timeout=120) as response:
        tmp_path.write_bytes(response.read())
    tmp_path.replace(out_path)


def main() -> None:
    rows = read_rows()
    ids = target_page_ids()
    targets = sorted({row["casp_target_id"] for row in rows})
    pdbs = sorted({row["pdb_id"].lower() for row in rows})

    for target in targets:
        out_path = Path(f"data/target_sequences/{target}.fasta")
        if out_path.exists() and out_path.stat().st_size > 0:
            continue
        if target not in ids:
            raise RuntimeError(f"No CASP14 target page id found for {target}")
        page = fetch_text(TARGET_URL.format(id=ids[target]))
        seq = parse_sequence(target, page)
        write_fasta(out_path, target, seq)
        print(f"Wrote {out_path} ({len(seq)} aa)")
        time.sleep(0.2)

    for pdb in pdbs:
        out_path = Path(f"data/reference_pdbs/raw/{pdb}.cif")
        if out_path.exists() and out_path.stat().st_size > 0:
            continue
        download_binary(RCSB_CIF_URL.format(pdb=pdb.upper()), out_path)
        print(f"Wrote {out_path}")
        time.sleep(0.2)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
