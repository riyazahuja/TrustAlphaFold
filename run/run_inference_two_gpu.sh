#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export XDG_CACHE_HOME="$ROOT/.cache"
export TMPDIR=/tmp
DATA_DIR="$ROOT/data/colabfold_params"

CUDA_VISIBLE_DEVICES=0 conda run -n colabfold colabfold_batch "$ROOT/runs/shards/gpu0/input" "$ROOT/runs/outputs/gpu0" --data "$DATA_DIR" --model-type alphafold2_ptm --num-models 5 --num-recycle 3 --rank plddt &
pid0=$!
CUDA_VISIBLE_DEVICES=1 conda run -n colabfold colabfold_batch "$ROOT/runs/shards/gpu1/input" "$ROOT/runs/outputs/gpu1" --data "$DATA_DIR" --model-type alphafold2_ptm --num-models 5 --num-recycle 3 --rank plddt &
pid1=$!

wait "$pid0"
wait "$pid1"
