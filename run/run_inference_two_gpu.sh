#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export NUM_GPUS="${NUM_GPUS:-2}"
exec "$ROOT/run/run_inference.sh" "$@"
