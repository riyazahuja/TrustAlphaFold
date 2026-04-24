#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export MPLCONFIGDIR="$ROOT/.cache/matplotlib"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$MPLCONFIGDIR"

EVAL_JOBS="${EVAL_JOBS:-$(nproc 2>/dev/null || echo 8)}"
TRAJ_OUTPUTS_ROOT="${TRAJ_OUTPUTS_ROOT:-$ROOT/runs/trajectory_outputs}"
TRAJ_CANONICAL_ROOT="${TRAJ_CANONICAL_ROOT:-$ROOT/runs/trajectories}"
TRAJ_TABLE_DIR="${TRAJ_TABLE_DIR:-$ROOT/eval/tables}"
TRAJ_FIG_DIR="${TRAJ_FIG_DIR:-$ROOT/eval/figures}"

conda run -n colabfold python -B eval/scripts/evaluate_trajectories.py \
  --outputs-root "$TRAJ_OUTPUTS_ROOT" \
  --canonical-root "$TRAJ_CANONICAL_ROOT" \
  --table-dir "$TRAJ_TABLE_DIR" \
  --jobs "$EVAL_JOBS"
conda run -n colabfold python -B eval/scripts/plot_trajectory_results.py \
  --table-dir "$TRAJ_TABLE_DIR" \
  --fig-dir "$TRAJ_FIG_DIR"
