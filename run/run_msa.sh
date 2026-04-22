#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export XDG_CACHE_HOME="$ROOT/.cache"
export TMPDIR=/tmp

conda run -n colabfold colabfold_batch "$ROOT/runs/shards/gpu0/input" "$ROOT/runs/outputs/gpu0" --msa-only
conda run -n colabfold colabfold_batch "$ROOT/runs/shards/gpu1/input" "$ROOT/runs/outputs/gpu1" --msa-only
