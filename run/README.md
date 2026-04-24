# Runtime Scripts

The ColabFold runners now shard targets to the GPUs available at launch time.

GPU discovery order:

1. `GPU_IDS=0,1,3` uses exactly those GPU ids.
2. `CUDA_VISIBLE_DEVICES` is respected when already set by a scheduler or shell.
3. `nvidia-smi` is used to discover all local GPUs.
4. `NUM_GPUS=N` caps the discovered list to the first `N` workers, or creates ids `0..N-1` if discovery is unavailable.

Typical runs:

```bash
bash run/run_msa.sh
bash run/run_inference.sh
EVAL_JOBS=16 bash run/run_evaluation.sh
```

Trajectory runs:

```bash
# Pilot: T1025-D1, T1043-D1, T1036s1-D1
bash run/run_trajectory_inference.sh
bash run/run_trajectory_evaluation.sh

# Full 30-target trajectory experiment
TRAJ_SCOPE=all bash run/run_trajectory_inference.sh
bash run/run_trajectory_evaluation.sh
```

Useful overrides:

```bash
GPU_IDS=0,1,2,3 bash run/run_inference.sh
NUM_GPUS=2 bash run/run_inference.sh
NUM_MODELS=3 NUM_RECYCLE=1 bash run/run_inference.sh
COLABFOLD_EXTRA_ARGS="--overwrite-existing-results" bash run/run_inference.sh
DRY_RUN=1 GPU_IDS=0,1,2,3 bash run/run_inference.sh
DRY_RUN=1 SHARDS_ROOT=/tmp/shards_check OUTPUTS_ROOT=/tmp/outputs_check GPU_IDS=0,1,2,3 bash run/run_inference.sh
DRY_RUN=1 TRAJ_SCOPE=all GPU_IDS=0,1 bash run/run_trajectory_inference.sh
TRAJ_SAVE_ALL=0 bash run/run_trajectory_inference.sh
```

`run/run_msa.sh` still runs shard MSA generation serially by default. That avoids hammering the public ColabFold/MMseqs service while still preparing the same dynamic shard layout used by inference.

`run/run_trajectory_inference.sh` reuses existing `.a3m` files from `runs/outputs` by default, writes to `runs/trajectory_outputs`, and enables `--save-recycles --save-all` unless overridden.
