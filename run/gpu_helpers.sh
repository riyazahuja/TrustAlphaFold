#!/usr/bin/env bash

split_csv() {
  local value="$1"
  local token
  IFS=',' read -r -a _split_csv_tokens <<< "$value"
  for token in "${_split_csv_tokens[@]}"; do
    token="${token//[[:space:]]/}"
    if [[ -n "$token" ]]; then
      printf '%s\n' "$token"
    fi
  done
}

discover_gpu_ids() {
  if [[ -n "${GPU_IDS:-}" ]]; then
    split_csv "$GPU_IDS"
    return 0
  fi

  if [[ -n "${CUDA_VISIBLE_DEVICES:-}" && "$CUDA_VISIBLE_DEVICES" != "-1" && "$CUDA_VISIBLE_DEVICES" != "NoDevFiles" ]]; then
    split_csv "$CUDA_VISIBLE_DEVICES"
    return 0
  fi

  if command -v nvidia-smi >/dev/null 2>&1; then
    nvidia-smi --query-gpu=index --format=csv,noheader 2>/dev/null | awk 'NF {gsub(/[[:space:]]/, "", $0); print}'
    return 0
  fi

  return 1
}

build_worker_gpu_ids() {
  local discovered=("$@")
  local requested="${NUM_GPUS:-}"
  local idx

  if [[ -n "$requested" && ! "$requested" =~ ^[0-9]+$ ]]; then
    echo "NUM_GPUS must be a positive integer" >&2
    return 1
  fi
  if [[ -n "$requested" && "$requested" -lt 1 ]]; then
    echo "NUM_GPUS must be at least 1" >&2
    return 1
  fi

  if [[ ${#discovered[@]} -eq 0 && -n "$requested" ]]; then
    for ((idx = 0; idx < requested; idx++)); do
      printf '%s\n' "$idx"
    done
    return 0
  fi

  if [[ -n "$requested" ]]; then
    if (( requested > ${#discovered[@]} )); then
      echo "Requested NUM_GPUS=$requested but only discovered ${#discovered[@]} GPU id(s)" >&2
      return 1
    fi
    for ((idx = 0; idx < requested; idx++)); do
      printf '%s\n' "${discovered[$idx]}"
    done
    return 0
  fi

  if [[ ${#discovered[@]} -eq 0 ]]; then
    return 1
  fi

  printf '%s\n' "${discovered[@]}"
}

load_worker_gpu_ids() {
  mapfile -t DISCOVERED_GPU_IDS < <(discover_gpu_ids || true)
  mapfile -t WORKER_GPU_IDS < <(build_worker_gpu_ids "${DISCOVERED_GPU_IDS[@]}")
  if [[ ${#WORKER_GPU_IDS[@]} -eq 0 ]]; then
    echo "No GPUs discovered. Set GPU_IDS=0,1 or NUM_GPUS=N to override." >&2
    return 1
  fi
}

has_fastas() {
  local dir="$1"
  compgen -G "$dir/*.fasta" >/dev/null
}

has_colabfold_inputs() {
  local dir="$1"
  compgen -G "$dir/*.fasta" >/dev/null || compgen -G "$dir/*.a3m" >/dev/null
}
