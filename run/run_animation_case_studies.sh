#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export TRAJ_TARGET_IDS="${TRAJ_TARGET_IDS:-T1025-D1,T1043-D1,T1029-D1}"
export TRAJ_SCOPE="${TRAJ_SCOPE:-case_studies}"
export TRAJ_OUTPUTS_ROOT="${TRAJ_OUTPUTS_ROOT:-$ROOT/runs/trajectory_outputs_animation}"
export TRAJ_SHARDS_ROOT="${TRAJ_SHARDS_ROOT:-$ROOT/runs/trajectory_shards_animation}"
export NUM_MODELS="${NUM_MODELS:-1}"
export NUM_RECYCLE="${NUM_RECYCLE:-12}"
export RECYCLE_TOLERANCE="${RECYCLE_TOLERANCE:-0.0}"
export STOP_AT_SCORE="${STOP_AT_SCORE:-100}"
export TRAJ_SAVE_RECYCLES="${TRAJ_SAVE_RECYCLES:-1}"
export TRAJ_SAVE_ALL="${TRAJ_SAVE_ALL:-1}"
export TRAJ_OVERWRITE="${TRAJ_OVERWRITE:-1}"

bash "$ROOT/run/run_trajectory_inference.sh"
