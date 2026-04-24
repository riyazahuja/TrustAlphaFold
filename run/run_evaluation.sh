#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export MPLCONFIGDIR="$ROOT/.cache/matplotlib"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$MPLCONFIGDIR"

EVAL_JOBS="${EVAL_JOBS:-$(nproc 2>/dev/null || echo 8)}"

conda run -n colabfold python -B eval/scripts/aggregate_results.py --jobs "$EVAL_JOBS"
conda run -n colabfold python -B eval/scripts/plot_results.py
conda run -n colabfold python -B eval/scripts/write_notes.py
conda run -n colabfold python -B eval/scripts/write_case_studies.py
