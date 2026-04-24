#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/run/gpu_helpers.sh"
cd "$ROOT"

export XDG_CACHE_HOME="$ROOT/.cache"
export TMPDIR="${TMPDIR:-/tmp}"
export PYTHONDONTWRITEBYTECODE=1

DATA_DIR="${DATA_DIR:-$ROOT/data/colabfold_params}"
SHARDS_ROOT="${SHARDS_ROOT:-$ROOT/runs/shards}"
OUTPUTS_ROOT="${OUTPUTS_ROOT:-$ROOT/runs/outputs}"
NUM_MODELS="${NUM_MODELS:-5}"
NUM_RECYCLE="${NUM_RECYCLE:-3}"
RANK="${RANK:-plddt}"

load_worker_gpu_ids
num_workers="${#WORKER_GPU_IDS[@]}"

conda run -n colabfold python -B "$ROOT/eval/scripts/make_shards.py" \
  --num-shards "$num_workers" \
  --shards-root "$SHARDS_ROOT" \
  --outputs-root "$OUTPUTS_ROOT"

extra_args=()
if [[ -n "${COLABFOLD_EXTRA_ARGS:-}" ]]; then
  read -r -a extra_args <<< "$COLABFOLD_EXTRA_ARGS"
fi

pids=()
labels=()
for shard_idx in "${!WORKER_GPU_IDS[@]}"; do
  gpu_id="${WORKER_GPU_IDS[$shard_idx]}"
  input_dir="$SHARDS_ROOT/gpu${shard_idx}/input"
  output_dir="$OUTPUTS_ROOT/gpu${shard_idx}"

  if ! has_fastas "$input_dir"; then
    echo "Skipping gpu${shard_idx}: no FASTA files in $input_dir"
    continue
  fi

  mkdir -p "$output_dir"
  echo "Launching gpu${shard_idx} on CUDA_VISIBLE_DEVICES=$gpu_id"
  if [[ "${DRY_RUN:-0}" == "1" ]]; then
    echo "DRY_RUN: colabfold_batch $input_dir $output_dir"
    continue
  fi

  CUDA_VISIBLE_DEVICES="$gpu_id" conda run -n colabfold colabfold_batch \
    "$input_dir" \
    "$output_dir" \
    --data "$DATA_DIR" \
    --model-type alphafold2_ptm \
    --num-models "$NUM_MODELS" \
    --num-recycle "$NUM_RECYCLE" \
    --rank "$RANK" \
    "${extra_args[@]}" &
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
