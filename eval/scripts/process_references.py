#!/usr/bin/env python3
"""Trim raw mmCIF references to CASP14 target/domain residues and emit FASTAs."""

from __future__ import annotations

import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path

from Bio import pairwise2
from Bio.PDB import MMCIFParser, PDBIO, Select
from Bio.PDB.Polypeptide import is_aa, protein_letters_3to1_extended


BENCHMARK = Path("benchmark/benchmark_candidates30.csv")
SUMMARY = Path("eval/tables/preprocessing_summary.csv")


def read_fasta(path: Path) -> str:
    seq = []
    for line in path.read_text().splitlines():
        if not line.startswith(">"):
            seq.append(line.strip())
    return "".join(seq)


def parse_segments(text: str) -> list[tuple[int, int]]:
    segments = []
    for item in text.split(";"):
        start, end = [int(x) for x in item.split("-")]
        segments.append((start, end))
    return segments


def in_segments(pos: int, segments: list[tuple[int, int]]) -> bool:
    return any(start <= pos <= end for start, end in segments)


def aa1(residue) -> str | None:
    name = residue.get_resname().upper()
    if name in protein_letters_3to1_extended:
        return protein_letters_3to1_extended[name]
    return None


@dataclass(frozen=True)
class ChainResidue:
    index: int
    residue_id: tuple
    aa: str


def chain_residues(chain) -> list[ChainResidue]:
    residues = []
    for residue in chain:
        if residue.id[0] != " ":
            continue
        if not is_aa(residue, standard=False):
            continue
        code = aa1(residue)
        if code is None:
            continue
        if "CA" not in residue and not any(atom.element == "C" for atom in residue):
            continue
        residues.append(ChainResidue(len(residues), residue.id, code))
    return residues


def map_target_to_chain(target_seq: str, chain_seq: str) -> dict[int, int]:
    # Local alignment handles target sequences that are windows inside a longer PDB chain
    # and PDB chains with unresolved residues relative to the CASP target.
    alignments = pairwise2.align.localms(target_seq, chain_seq, 2, -1, -8, -1, one_alignment_only=True)
    if not alignments:
        raise RuntimeError("No target-chain alignment found")
    aln_t, aln_c, score, _start, _end = alignments[0]
    matches = sum(1 for a, b in zip(aln_t, aln_c) if a == b and a != "-" and b != "-")
    aligned = sum(1 for a, b in zip(aln_t, aln_c) if a != "-" and b != "-")
    if aligned == 0 or matches / aligned < 0.85:
        raise RuntimeError(f"Low identity target-chain alignment: {matches}/{aligned}")

    target_pos = 0
    chain_pos = 0
    mapping: dict[int, int] = {}
    for a, b in zip(aln_t, aln_c):
        if a != "-":
            target_pos += 1
        if b != "-":
            chain_pos += 1
        if a != "-" and b != "-":
            mapping[target_pos] = chain_pos - 1
    return mapping


class ResidueSelect(Select):
    def __init__(self, chain_id: str, residue_ids: set[tuple]):
        self.chain_id = chain_id
        self.residue_ids = residue_ids

    def accept_model(self, model):
        return 1 if model.id == 0 else 0

    def accept_chain(self, chain):
        return 1 if chain.id == self.chain_id else 0

    def accept_residue(self, residue):
        return 1 if residue.id in self.residue_ids else 0

    def accept_atom(self, atom):
        altloc = atom.get_altloc()
        return 1 if altloc in (" ", "", "A") else 0


def write_fasta(path: Path, name: str, seq: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    wrapped = "\n".join(seq[i : i + 80] for i in range(0, len(seq), 80))
    path.write_text(f">{name}\n{wrapped}\n")


def process_row(row: dict[str, str], parser: MMCIFParser) -> dict[str, str | int | float]:
    target_id = row["target_id"]
    target_seq = read_fasta(Path(row["target_sequence_path"]))
    cif_path = Path(f"data/reference_pdbs/raw/{row['pdb_id'].lower()}.cif")
    structure = parser.get_structure(row["pdb_id"], str(cif_path))
    model = structure[0]
    if row["chain_id"] not in model:
        raise RuntimeError(f"{target_id}: chain {row['chain_id']} not found in {cif_path}")
    chain = model[row["chain_id"]]
    residues = chain_residues(chain)
    chain_seq = "".join(r.aa for r in residues)
    mapping = map_target_to_chain(target_seq, chain_seq)
    segments = parse_segments(row["domain_segments"])

    selected_indices = []
    missing_target_positions = []
    for pos in range(1, len(target_seq) + 1):
        if not in_segments(pos, segments):
            continue
        if pos not in mapping:
            missing_target_positions.append(pos)
            continue
        selected_indices.append(mapping[pos])

    selected_indices = sorted(set(selected_indices))
    selected_residues = [residues[i] for i in selected_indices]
    selected_ids = {r.residue_id for r in selected_residues}
    selected_seq = "".join(r.aa for r in selected_residues)

    ref_path = Path(row["reference_pdb_path"])
    ref_path.parent.mkdir(parents=True, exist_ok=True)
    io = PDBIO()
    io.set_structure(structure)
    io.save(str(ref_path), ResidueSelect(row["chain_id"], selected_ids))
    write_fasta(Path(row["sequence_fasta_path"]), target_id, selected_seq)

    expected_len = int(row["domain_length"])
    resolved_len = len(selected_seq)
    return {
        "target_id": target_id,
        "pdb_id": row["pdb_id"],
        "chain_id": row["chain_id"],
        "expected_domain_length": expected_len,
        "resolved_reference_length": resolved_len,
        "missing_domain_residues": expected_len - resolved_len,
        "target_sequence_length": len(target_seq),
        "chain_resolved_length": len(chain_seq),
        "fraction_resolved": round(resolved_len / expected_len, 4) if expected_len else math.nan,
        "status": "ok" if resolved_len > 0 else "empty_reference",
    }


def main() -> None:
    with BENCHMARK.open(newline="") as handle:
        rows = list(csv.DictReader(handle))

    parser = MMCIFParser(QUIET=True)
    summaries = []
    for row in rows:
        summary = process_row(row, parser)
        summaries.append(summary)
        print(
            f"{summary['target_id']}: {summary['resolved_reference_length']}/"
            f"{summary['expected_domain_length']} resolved residues"
        )

    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    with SUMMARY.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summaries[0].keys()))
        writer.writeheader()
        writer.writerows(summaries)
    print(f"Wrote {SUMMARY}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
