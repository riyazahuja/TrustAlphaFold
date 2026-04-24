# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a CASP14 protein structure prediction benchmark project that evaluates ColabFold/AlphaFold2 on 30 curated CASP14 targets. The pipeline covers data preparation, ColabFold inference (MSA + model), structural evaluation via USalign, and analysis/visualization.

## Environment

Activate the ColabFold conda environment before running any pipeline scripts:

```bash
conda activate colabfold
```

For PyMOL rendering (case studies / slide images):

```bash
conda activate pymol_render
```

External tools required on PATH: `colabfold_batch`, `USalign`, `pymol`.

## Pipeline Execution

The full pipeline runs in four sequential phases:

```bash
bash run/run_msa.sh                        # MSA generation (serial, uses public MMseqs2 server)
bash run/run_inference.sh                  # Structure inference (parallel across GPUs)
EVAL_JOBS=16 bash run/run_evaluation.sh    # Aggregate results, plot figures, write notes
bash run/run_animation_pipeline.sh         # Optional: recycle trajectory animations
```

**Key environment variable overrides:**

| Variable | Default | Purpose |
|---|---|---|
| `GPU_IDS` | auto-detected | Comma-separated GPU IDs to use |
| `NUM_GPUS` | auto-detected | Number of GPUs to request |
| `NUM_MODELS` | 5 | ColabFold models per target |
| `NUM_RECYCLE` | 3 | Recycle iterations |
| `EVAL_JOBS` | 8 | Parallel evaluation workers |
| `TRAJ_SCOPE` | `pilot` | Trajectory scope: `pilot` or `all` |
| `DRY_RUN` | unset | Set to `1` to print commands without executing |

## Data Preparation (one-time)

```bash
python prepare_benchmark.py          # Generates benchmark/casp14_benchmark.csv
python download_references.py        # Downloads mmCIF files from RCSB
python process_references.py         # Aligns/trims chains → processed PDB + FASTA
```

These write into `data/` (gitignored). The `benchmark/` CSVs are committed.

## Evaluation Scripts (run individually)

```bash
python eval/aggregate_results.py     # Finds rank_001 predictions, runs USalign, writes results_master.csv
python eval/plot_results.py          # Generates 5 figures in eval/figures/
python eval/write_notes.py           # Writes eval/results_notes.md with aggregate stats
python eval/write_case_studies.py    # Writes PyMOL .pml scripts in eval/case_studies/
python eval/render_structures.py     # Renders case study PNGs via PyMOL (requires pymol_render env)
```

## Architecture

### Data Flow

```
benchmark/*.csv  →  make_shards.py  →  runs/shards/shard_assignments.csv
data/fastas/     →  colabfold_batch (MSA)  →  runs/*/a3m/
                 →  colabfold_batch (infer) →  runs/*/predictions/*.pdb + scores.json
data/references/ ←  download_references.py + process_references.py
                 →  aggregate_results.py (USalign) →  eval/results_master.csv
                 →  plot_results.py → eval/figures/*.png
```

### Key files and their roles

- `benchmark/casp14_benchmark.csv` — 30-target benchmark with PDB IDs, chain, domain segments, difficulty category (TBM-easy / TBM-hard / FM/TBM / FM), and sequence length.
- `benchmark/casp14_core.csv` — 24-target core subset (excludes 6 backups).
- `make_shards.py` — Distributes targets across N GPUs, balanced by sequence length.
- `run/gpu_helpers.sh` — Sourced by inference scripts to discover GPU IDs and spawn per-GPU workers.
- `eval/aggregate_results.py` — Central evaluation script; selects rank_001 PDB, parses pLDDT/PAE from ColabFold JSON scores, runs USalign against processed references, writes `eval/results_master.csv`.
- `eval/results_master.csv` — Final 30-row results table (columns: `target_id`, `tm_score_refnorm`, `rmsd`, `mean_plddt`, `category`, `length`, `status`).

### Trajectory / Animation Pipeline

`run/run_trajectory_inference.sh` re-runs ColabFold with per-recycle snapshot outputs, saving intermediate PDBs under `runs/trajectories/`. `evaluate_trajectories.py` measures TM-score/RMSD at each recycle step. `make_trajectory_animations.py` interpolates between snapshots and writes `.mp4` files via matplotlib or PyMOL.

## Output Locations

- `eval/figures/` — 5 publication figures (PNG, 220 dpi)
- `eval/tables/` — Per-category summary CSVs
- `eval/animations/` — Recycle trajectory MP4s
- `eval/case_studies/` — PyMOL scripts and rendered PNGs
- `paper/results_notes.md` — Auto-generated markdown with aggregate metrics table
- `runs/` — All ColabFold outputs (gitignored)
