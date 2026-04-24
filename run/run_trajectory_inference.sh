#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/run/gpu_helpers.sh"
cd "$ROOT"

export XDG_CACHE_HOME="$ROOT/.cache"
export TMPDIR="${TMPDIR:-/tmp}"
export PYTHONDONTWRITEBYTECODE=1

DATA_DIR="${DATA_DIR:-$ROOT/data/colabfold_params}"
SHARDS_ROOT="${TRAJ_SHARDS_ROOT:-$ROOT/runs/trajectory_shards}"
OUTPUTS_ROOT="${TRAJ_OUTPUTS_ROOT:-$ROOT/runs/trajectory_outputs}"
A3M_ROOT="${TRAJ_A3M_ROOT:-$ROOT/runs/outputs}"
NUM_MODELS="${NUM_MODELS:-5}"
NUM_RECYCLE="${NUM_RECYCLE:-3}"
RANK="${RANK:-plddt}"
RECYCLE_TOLERANCE="${RECYCLE_TOLERANCE:-0.0}"
STOP_AT_SCORE="${STOP_AT_SCORE:-100}"
TRAJ_SCOPE="${TRAJ_SCOPE:-pilot}"
TRAJ_SAVE_RECYCLES="${TRAJ_SAVE_RECYCLES:-1}"
TRAJ_SAVE_ALL="${TRAJ_SAVE_ALL:-1}"
TRAJ_OVERWRITE="${TRAJ_OVERWRITE:-0}"

if [[ -n "${TRAJ_TARGET_IDS:-}" ]]; then
  TARGET_IDS="$TRAJ_TARGET_IDS"
elif [[ "$TRAJ_SCOPE" == "pilot" ]]; then
  TARGET_IDS="T1025-D1,T1043-D1,T1036s1-D1"
elif [[ "$TRAJ_SCOPE" == "all" ]]; then
  TARGET_IDS=""
else
  echo "TRAJ_SCOPE must be 'pilot' or 'all' unless TRAJ_TARGET_IDS is set" >&2
  exit 1
fi

load_worker_gpu_ids
num_workers="${#WORKER_GPU_IDS[@]}"

shard_args=(
  --num-shards "$num_workers"
  --shards-root "$SHARDS_ROOT"
  --outputs-root "$OUTPUTS_ROOT"
  --input-mode a3m
  --a3m-root "$A3M_ROOT"
)
if [[ -n "$TARGET_IDS" ]]; then
  shard_args+=(--target-ids "$TARGET_IDS")
fi

conda run -n colabfold python -B "$ROOT/eval/scripts/make_shards.py" "${shard_args[@]}"

colabfold_flags=(
  --data "$DATA_DIR"
  --model-type alphafold2_ptm
  --num-models "$NUM_MODELS"
  --num-recycle "$NUM_RECYCLE"
  --recycle-early-stop-tolerance "$RECYCLE_TOLERANCE"
  --stop-at-score "$STOP_AT_SCORE"
  --rank "$RANK"
)
if [[ "$TRAJ_SAVE_RECYCLES" == "1" ]]; then
  colabfold_flags+=(--save-recycles)
fi
if [[ "$TRAJ_SAVE_ALL" == "1" ]]; then
  colabfold_flags+=(--save-all)
fi
if [[ "$TRAJ_OVERWRITE" == "1" ]]; then
  colabfold_flags+=(--overwrite-existing-results)
fi
if [[ -n "${COLABFOLD_EXTRA_ARGS:-}" ]]; then
  read -r -a extra_args <<< "$COLABFOLD_EXTRA_ARGS"
  colabfold_flags+=("${extra_args[@]}")
fi

pids=()
labels=()
for shard_idx in "${!WORKER_GPU_IDS[@]}"; do
  gpu_id="${WORKER_GPU_IDS[$shard_idx]}"
  input_dir="$SHARDS_ROOT/gpu${shard_idx}/input"
  output_dir="$OUTPUTS_ROOT/gpu${shard_idx}"

  if ! has_colabfold_inputs "$input_dir"; then
    echo "Skipping gpu${shard_idx}: no ColabFold input files in $input_dir"
    continue
  fi

  mkdir -p "$output_dir"
  echo "Launching trajectory gpu${shard_idx} on CUDA_VISIBLE_DEVICES=$gpu_id"
  if [[ "${DRY_RUN:-0}" == "1" ]]; then
    echo "DRY_RUN: colabfold_batch $input_dir $output_dir ${colabfold_flags[*]}"
    continue
  fi

  CUDA_VISIBLE_DEVICES="$gpu_id" conda run -n colabfold colabfold_batch \
    "$input_dir" \
    "$output_dir" \
    "${colabfold_flags[@]}" &
  pids+=("$!")
  labels+=("gpu${shard_idx}")
done

status=0
for idx in "${!pids[@]}"; do
  if ! wait "${pids[$idx]}"; then
    echo "${labels[$idx]} failed" >&2
    status=1
  fi
done

exit "$status"
