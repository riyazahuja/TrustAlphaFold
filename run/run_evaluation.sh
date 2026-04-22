#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export MPLCONFIGDIR="$ROOT/.cache/matplotlib"
mkdir -p "$MPLCONFIGDIR"

conda run -n colabfold python eval/scripts/aggregate_results.py
conda run -n colabfold python eval/scripts/plot_results.py
conda run -n colabfold python eval/scripts/write_notes.py
conda run -n colabfold python eval/scripts/write_case_studies.py
