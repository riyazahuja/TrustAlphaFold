#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/run/gpu_helpers.sh"
cd "$ROOT"

export XDG_CACHE_HOME="$ROOT/.cache"
export TMPDIR="${TMPDIR:-/tmp}"
export PYTHONDONTWRITEBYTECODE=1
SHARDS_ROOT="${SHARDS_ROOT:-$ROOT/runs/shards}"
OUTPUTS_ROOT="${OUTPUTS_ROOT:-$ROOT/runs/outputs}"

if [[ -n "${NUM_SHARDS:-}" ]]; then
  export NUM_GPUS="$NUM_SHARDS"
fi

load_worker_gpu_ids
num_workers="${#WORKER_GPU_IDS[@]}"

conda run -n colabfold python -B "$ROOT/eval/scripts/make_shards.py" \
  --num-shards "$num_workers" \
  --shards-root "$SHARDS_ROOT" \
  --outputs-root "$OUTPUTS_ROOT"

extra_args=()
if [[ -n "${MSA_EXTRA_ARGS:-}" ]]; then
  read -r -a extra_args <<< "$MSA_EXTRA_ARGS"
fi

for shard_idx in "${!WORKER_GPU_IDS[@]}"; do
  input_dir="$SHARDS_ROOT/gpu${shard_idx}/input"
  output_dir="$OUTPUTS_ROOT/gpu${shard_idx}"

  if ! has_fastas "$input_dir"; then
    echo "Skipping gpu${shard_idx}: no FASTA files in $input_dir"
    continue
  fi

  mkdir -p "$output_dir"
  echo "Running MSA shard gpu${shard_idx}"
  if [[ "${DRY_RUN:-0}" == "1" ]]; then
    echo "DRY_RUN: colabfold_batch $input_dir $output_dir --msa-only"
    continue
  fi

  conda run -n colabfold colabfold_batch "$input_dir" "$output_dir" --msa-only "${extra_args[@]}"
done
