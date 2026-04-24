#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export MPLCONFIGDIR="$ROOT/.cache/matplotlib"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$MPLCONFIGDIR"

TRAJ_OUTPUTS_ROOT="${TRAJ_OUTPUTS_ROOT:-$ROOT/runs/trajectory_outputs_animation}"
TRAJ_CANONICAL_ROOT="${TRAJ_CANONICAL_ROOT:-$ROOT/runs/trajectories_animation}"
TRAJ_TABLE_DIR="${TRAJ_TABLE_DIR:-$ROOT/eval/tables_animation}"
TRAJ_FIG_DIR="${TRAJ_FIG_DIR:-$ROOT/eval/figures_animation}"
ANIM_OUTPUT_DIR="${ANIM_OUTPUT_DIR:-$ROOT/eval/animations}"
ANIM_TARGETS="${ANIM_TARGETS:-T1025-D1,T1043-D1,T1029-D1}"
ANIM_FRAMES_BETWEEN="${ANIM_FRAMES_BETWEEN:-12}"
ANIM_FPS="${ANIM_FPS:-24}"
PYMOL_EXE="${PYMOL_EXE:-/home/riyaza/miniconda3/envs/pymol_render/bin/pymol}"

TRAJ_OUTPUTS_ROOT="$TRAJ_OUTPUTS_ROOT" bash "$ROOT/run/run_animation_case_studies.sh"

TRAJ_OUTPUTS_ROOT="$TRAJ_OUTPUTS_ROOT" \
TRAJ_CANONICAL_ROOT="$TRAJ_CANONICAL_ROOT" \
TRAJ_TABLE_DIR="$TRAJ_TABLE_DIR" \
TRAJ_FIG_DIR="$TRAJ_FIG_DIR" \
bash "$ROOT/run/run_trajectory_evaluation.sh"

conda run -n colabfold python -B "$ROOT/eval/scripts/make_trajectory_animations.py" \
  --table-dir "$TRAJ_TABLE_DIR" \
  --output-dir "$ANIM_OUTPUT_DIR" \
  --targets "$ANIM_TARGETS" \
  --frames-between "$ANIM_FRAMES_BETWEEN" \
  --fps "$ANIM_FPS" \
  --molecule-renderer auto \
  --pymol-exe "$PYMOL_EXE"
