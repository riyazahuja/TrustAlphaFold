# CASP14 AlphaFold2 replication benchmark and execution plan

A strong final-project design is to use a **domain-level CASP14 evaluation-unit benchmark**, not a whole-target benchmark, because CASP14 itself classified many targets at the evaluation-unit/domain level and the official assessors explicitly split multidomain cases for assessment. Using that logic, the most practical benchmark here is **30 candidates with a 24-target core**, where the core favors officially classified single-chain/domain units with released PDB structures, tractable sequence lengths, and minimal multimer confounding. The resulting workflow is straightforward: download the released reference structures, generate per-target FASTAs and processed reference PDBs, run **ColabFold** monomer inference with a single serial MSA stage followed by parallel inference across your 8× entity["company","NVIDIA","gpu vendor"] L40S GPUs, then evaluate the top-ranked model per target with **US-align** plus ColabFold’s own pLDDT/PAE outputs. This gives you a clean paper centered on directional replication of the published CASP14 claims from AlphaFold2 by entity["company","DeepMind","ai lab"] and on practical confidence analysis using pLDDT/PAE guidance from entity["organization","EMBL-EBI","Hinxton, Cambridgeshire, UK"]. citeturn5search4turn6view0turn24view0turn13search1turn13search2turn10search1turn25view0turn25view1

## Benchmark definition

The benchmark below is built from the official CASP14 **domain definitions and classifications**, the official CASP14 target list with released PDB entries, and the widely used ElofssonLab CASP14 target-to-PDB mapping notes. That is the right level of granularity for your project, because CASP14 assigned difficulty labels to **evaluation units**, not just whole targets, and explicitly tied the categories TBM-easy, TBM-hard, FM/TBM, and FM to the amount of homologous structural information available. citeturn6view0turn1view1turn1view0turn24view0

The **24-target core** is:

- **TBM-easy:** T1024-D1, T1024-D2, T1025-D1  
- **TBM-hard:** T1026-D1, T1030-D1, T1030-D2, T1032-D1, T1046s2-D1, T1056-D1, T1099-D1  
- **FM/TBM:** T1035-D1, T1038-D2, T1046s1-D1, T1082-D1  
- **FM:** T1029-D1, T1031-D1, T1033-D1, T1038-D1, T1039-D1, T1040-D1, T1041-D1, T1043-D1, T1049-D1, T1064-D1  

That selection is justified by four rules. First, it preserves the official CASP14 difficulty categories rather than inventing your own difficulty labels. Second, it excludes monomer cases that are unusually confounded by assembly context, such as the flagellar subunit case discussed by the CASP14 overview, where the monomer fold is strongly influenced by neighboring subunits. Third, it keeps the core mostly in a short-to-medium length regime so the benchmark finishes quickly and reproducibly on local hardware. Fourth, it includes **one hard NMR outlier** as a legitimate failure case, but does not let the benchmark be dominated by NMR/dynamic edge cases. citeturn24view0turn6view0

The CSV block below is the **30-row candidate set**. Use the 24 `include_core=yes` rows for the main paper. Use the 6 `include_core=backup` rows only if a core mapping fails, or for a clearly labeled sensitivity appendix. The `pdb_start` and `pdb_end` values are the intended raw residue-number bounds for the processed reference where confidence is high; if a row notes verification, do a quick author-numbering check when you download the mmCIF. citeturn6view0turn1view0turn26search0turn27search0turn29search0turn28search6turn30search3

```csv
target_id,casp_category,pdb_id,chain_id,length,pdb_start,pdb_end,domain_flag,include_core,reason,sequence_fasta_path,reference_pdb_path,notes on missing residues/alt_conf
T1024-D1,TBM-easy,6t1z,A,193,2,194,yes,yes,"clean contiguous domain split","data/fasta/T1024-D1.fasta","data/reference_pdbs/processed/T1024-D1_ref.pdb","full target missing 1 and 407-408"
T1024-D2,TBM-easy,6t1z,A,204,203,406,yes,yes,"clean contiguous domain split","data/fasta/T1024-D2.fasta","data/reference_pdbs/processed/T1024-D2_ref.pdb","full target missing 1 and 407-408"
T1025-D1,TBM-easy,6uv6,A,257,12,268,yes,yes,"easy single-domain control","data/fasta/T1025-D1.fasta","data/reference_pdbs/processed/T1025-D1_ref.pdb","RCSB/PDBj show chain A; verify N-terminal extra residues on download"
T1026-D1,TBM-hard,6s44,A,146,27,172,yes,yes,"short explicit TBM-hard mapping","data/fasta/T1026-D1.fasta","data/reference_pdbs/processed/T1026-D1_ref.pdb","full target missing 1-26"
T1029-D1,FM,6uf2,A,125,1,125,yes,yes,"short FM control and useful failure case","data/fasta/T1029-D1.fasta","data/reference_pdbs/processed/T1029-D1_ref.pdb","single-chain NMR target; best-defined residues mainly 3-19,29-46,53-122"
T1030-D1,TBM-hard,6poo,A,154,126,279,yes,yes,"domain 1 of multidomain target","data/fasta/T1030-D1.fasta","data/reference_pdbs/processed/T1030-D1_ref.pdb","no missing residues noted"
T1030-D2,TBM-hard,6poo,A,119,280,398,yes,yes,"domain 2 of multidomain target","data/fasta/T1030-D2.fasta","data/reference_pdbs/processed/T1030-D2_ref.pdb","no missing residues noted"
T1031-D1,FM,6vr4,A,95,2,96,yes,yes,"short FM domain from 6vr4 series","data/fasta/T1031-D1.fasta","data/reference_pdbs/processed/T1031-D1_ref.pdb","no missing residues noted"
T1032-D1,TBM-hard,6n64,C,170,1715,1884,yes,yes,"resolved core after large terminal omissions","data/fasta/T1032-D1.fasta","data/reference_pdbs/processed/T1032-D1_ref.pdb","full target missing 1-94 and 270-284"
T1033-D1,FM,6vr4,A,100,97,196,yes,yes,"short FM domain from 6vr4 series","data/fasta/T1033-D1.fasta","data/reference_pdbs/processed/T1033-D1_ref.pdb","no missing residues noted"
T1035-D1,FM/TBM,6vr4,A,102,unspecified,unspecified,yes,yes,"small intermediate-difficulty domain","data/fasta/T1035-D1.fasta","data/reference_pdbs/processed/T1035-D1_ref.pdb","resolve exact subrange on chain A by sequence match"
T1038-D1,FM,6ya2,A,114,9,122,yes,yes,"FM half of split target","data/fasta/T1038-D1.fasta","data/reference_pdbs/processed/T1038-D1_ref.pdb","6ya2 has multiple monomer copies; use representative chain A and verify numbering"
T1038-D2,FM/TBM,6ya2,A,76,123,198,yes,yes,"short intermediate companion domain","data/fasta/T1038-D2.fasta","data/reference_pdbs/processed/T1038-D2_ref.pdb","6ya2 has multiple monomer copies; use representative chain A and verify numbering"
T1039-D1,FM,6vr4,A,161,370,530,yes,yes,"contiguous FM domain with explicit mapping","data/fasta/T1039-D1.fasta","data/reference_pdbs/processed/T1039-D1_ref.pdb","no missing residues noted"
T1040-D1,FM,6vr4,A,130,1372,1501,yes,yes,"contiguous FM domain with explicit mapping","data/fasta/T1040-D1.fasta","data/reference_pdbs/processed/T1040-D1_ref.pdb","no missing residues noted"
T1041-D1,FM,6vr4,A,242,1502,1743,yes,yes,"longest core FM domain but still tractable","data/fasta/T1041-D1.fasta","data/reference_pdbs/processed/T1041-D1_ref.pdb","no missing residues noted"
T1043-D1,FM,6vr4,A,148,1997,2144,yes,yes,"contiguous FM domain with explicit mapping","data/fasta/T1043-D1.fasta","data/reference_pdbs/processed/T1043-D1_ref.pdb","no missing residues noted"
T1046s1-D1,FM/TBM,6px4,R,72,24,95,yes,yes,"very short intermediate subtarget","data/fasta/T1046s1-D1.fasta","data/reference_pdbs/processed/T1046s1-D1_ref.pdb","full target missing 73-74"
T1046s2-D1,TBM-hard,6px4,T,141,78,218,yes,yes,"hard partner subtarget for paired comparison","data/fasta/T1046s2-D1.fasta","data/reference_pdbs/processed/T1046s2-D1_ref.pdb","domain begins at target residue 2"
T1049-D1,FM,6y4f,A,134,25,158,yes,yes,"short FM target with explicit mapping","data/fasta/T1049-D1.fasta","data/reference_pdbs/processed/T1049-D1_ref.pdb","full target missing 135-141"
T1056-D1,TBM-hard,6yj1,A,169,13,181,yes,yes,"good-size TBM-hard monomer","data/fasta/T1056-D1.fasta","data/reference_pdbs/processed/T1056-D1_ref.pdb","N-terminal expression tag unresolved; verify author numbering"
T1064-D1,FM,7jtl,A,92,18,121,yes,yes,"small FM case highlighted in CASP14 overview","data/fasta/T1064-D1.fasta","data/reference_pdbs/processed/T1064-D1_ref.pdb","discontinuous domain 3-47,60-106; full target missing 1-2 and 50-51"
T1082-D1,FM/TBM,6x6o,A,75,23,97,yes,yes,"short intermediate target for balance","data/fasta/T1082-D1.fasta","data/reference_pdbs/processed/T1082-D1_ref.pdb","verify author numbering on download"
T1099-D1,TBM-hard,6ygh,A,178,11,188,yes,yes,"late-round TBM-hard target with explicit mapping","data/fasta/T1099-D1.fasta","data/reference_pdbs/processed/T1099-D1_ref.pdb","full target missing 189-262"
T1027-D1,FM,7d2o,A,99,unspecified,unspecified,yes,backup,"backup FM NMR/discontinuous domain","data/fasta/T1027-D1.fasta","data/reference_pdbs/processed/T1027-D1_ref.pdb","discontinuous 8-18,34-81,95-134; NMR outlier"
T1036s1-D1,TBM-easy,6vn1,A,621,115,736,yes,backup,"long easy backup only","data/fasta/T1036s1-D1.fasta","data/reference_pdbs/processed/T1036s1-D1_ref.pdb","internal missing 351-388; runtime-heavy"
T1037-D1,FM,6vr4,A,404,337,901,yes,backup,"long FM stress-test backup","data/fasta/T1037-D1.fasta","data/reference_pdbs/processed/T1037-D1_ref.pdb","target break 369-531 in full target"
T1042-D1,FM,6vr4,A,276,unspecified,unspecified,yes,backup,"FM backup with mapping complexity","data/fasta/T1042-D1.fasta","data/reference_pdbs/processed/T1042-D1_ref.pdb","full target has break 1997-2144 and missing 277-289"
T1030-D0,MultiDom,6poo,A,273,126,398,no,backup,"whole-target sensitivity control","data/fasta/T1030-D0.fasta","data/reference_pdbs/processed/T1030-D0_ref.pdb","backup only; main benchmark should use D1/D2"
T1038-D0,MultiDom,6ya2,A,190,9,198,no,backup,"whole-target sensitivity control","data/fasta/T1038-D0.fasta","data/reference_pdbs/processed/T1038-D0_ref.pdb","backup only; main benchmark should use D1/D2"
```

## Data preparation and sharding

The high-level pipeline should be: **official benchmark CSV → raw RCSB downloads → processed reference PDBs and FASTAs → serial MSA generation → 8-way GPU inference → US-align evaluation → results_master.csv → figures/tables**. That order matters because the official ColabFold docs explicitly allow a two-step workflow with `--msa-only`, and they also caution that the public MSA server should be accessed serially from one IP rather than blasted in parallel. For local databases, the official docs note roughly **940 GB** of storage for database setup and substantial RAM requirements, so for a 24-target class benchmark the public-server two-step path is the sane choice. citeturn12view0turn13search2

```mermaid
flowchart TD
    A[benchmark_candidates30.csv] --> B[benchmark_core24.csv]
    B --> C[download raw mmCIFs from RCSB]
    C --> D[build processed reference PDBs]
    C --> E[build per-target FASTA files]
    E --> F[create 8 shard input dirs]
    F --> G[serial ColabFold MSA-only stage]
    G --> H[8 parallel ColabFold inference jobs]
    H --> I[collect rank_001 PDB and scores JSON]
    D --> J[US-align against processed references]
    I --> J
    J --> K[results_master.csv]
    K --> L[plots, tables, case-study superpositions]
```

A clean file layout is:

```text
project/
  benchmark/
    benchmark_candidates30.csv
    benchmark_core24.csv
  data/
    reference_pdbs/
      raw/
      processed/
    fasta/
  runs/
    shards/
      gpu0/input/
      gpu1/input/
      gpu2/input/
      gpu3/input/
      gpu4/input/
      gpu5/input/
      gpu6/input/
      gpu7/input/
    outputs/
      gpu0/
      gpu1/
      gpu2/
      gpu3/
      gpu4/
      gpu5/
      gpu6/
      gpu7/
  eval/
    scripts/
    results_master.csv
    figures/
    tables/
```

Download the unique raw structures once:

```bash
mkdir -p data/reference_pdbs/raw
for pdb in 6t1z 6uv6 6s44 6uf2 6poo 6vr4 6n64 6ya2 6px4 6y4f 6yj1 7jtl 6x6o 6ygh 7d2o 6vn1; do
  curl -L "https://files.rcsb.org/download/${pdb}.cif" \
    -o "data/reference_pdbs/raw/${pdb}.cif"
done
```

Then do this preprocessing in order:

1. **Write `benchmark_core24.csv`** by filtering the 30-row CSV to `include_core=yes`.
2. **Build processed reference structures**: one PDB per target, trimmed to the correct chain and residue range. For explicit rows, extract directly. For `T1035-D1`, do a one-time sequence-match on chain A of `6vr4` to identify the 102-residue window and then freeze that answer into the CSV. For `T1064-D1`, extract the discontinuous segments listed in the notes. Use altLoc `A` or blank if alternates exist.
3. **Build FASTAs**: use the exact processed-reference amino-acid sequence you will evaluate against. This is slightly more practical than trying to recreate every unresolved CASP residue and is consistent with your stated plan to evaluate only residues shared between prediction and reference.
4. **Create shard input directories** and place one FASTA per target in the assigned shard.
5. **Run `--msa-only` sequentially**, one shard after another, using the same output directory you will later use for prediction.
6. **Run inference in parallel**, one shard per GPU.

The 8-GPU sharding below balances the core well by total amino-acid count. The FASTA filenames are exactly the filenames already listed in the CSV. This is the schedule I would actually use.  

| GPU | Total aa | FASTAs |
|---|---:|---|
| gpu0 | 448 | `T1025-D1.fasta`, `T1030-D2.fasta`, `T1046s1-D1.fasta` |
| gpu1 | 442 | `T1041-D1.fasta`, `T1029-D1.fasta`, `T1082-D1.fasta` |
| gpu2 | 410 | `T1024-D2.fasta`, `T1040-D1.fasta`, `T1038-D2.fasta` |
| gpu3 | 419 | `T1024-D1.fasta`, `T1049-D1.fasta`, `T1064-D1.fasta` |
| gpu4 | 414 | `T1099-D1.fasta`, `T1046s2-D1.fasta`, `T1031-D1.fasta` |
| gpu5 | 418 | `T1032-D1.fasta`, `T1026-D1.fasta`, `T1035-D1.fasta` |
| gpu6 | 417 | `T1056-D1.fasta`, `T1043-D1.fasta`, `T1033-D1.fasta` |
| gpu7 | 429 | `T1039-D1.fasta`, `T1030-D1.fasta`, `T1038-D1.fasta` |

Within each shard, prefix the files `01_`, `02_`, `03_` in descending length order so the longest job launches first on each GPU.

## ColabFold environment and execution

The most robust setup on 8×L40S is the **official CUDA 12 Docker image** from the ColabFold repository on entity["company","GitHub","developer platform"]. The official README also supports a native `conda`/`pip` path with `openmm[cuda12]`, `jax[cuda]`, `kalign2`, `hhsuite`, and `mmseqs2`. Given that the L40S provides **48 GB** of memory per GPU, either route is viable, but Docker is less likely to waste time on dependency breakage. citeturn12view0turn10search1

Recommended environment setup:

```bash
# Docker route
docker pull ghcr.io/sokrypton/colabfold:1.6.1-cuda12

# Native route from official README
conda create -n colabfold -c conda-forge -c bioconda \
  python=3.13 kalign2=2.04 hhsuite=3.3.0 mmseqs2=18.8cc5c
conda activate colabfold
pip install colabfold[alphafold,openmm] jax[cuda] openmm[cuda12]

# sanity check
python - <<'PY'
import jax
print(jax.devices())
PY
```

Main execution policy:

- **Do not** launch eight separate public-MSA jobs at once.
- **Do** run the MSA stage serially, shard by shard.
- **Do** run the prediction stage in parallel across all eight GPUs.
- **Do not** use Amber relaxation in the main benchmark. It adds time and does not change the central story of the paper, which is backbone/global accuracy replication.
- **Do** keep all five model outputs, but evaluate only `rank_001` in the main analysis.

Serial MSA stage:

```bash
# native example; repeat shard-by-shard
colabfold_batch runs/shards/gpu0/input runs/outputs/gpu0 --msa-only
colabfold_batch runs/shards/gpu1/input runs/outputs/gpu1 --msa-only
colabfold_batch runs/shards/gpu2/input runs/outputs/gpu2 --msa-only
colabfold_batch runs/shards/gpu3/input runs/outputs/gpu3 --msa-only
colabfold_batch runs/shards/gpu4/input runs/outputs/gpu4 --msa-only
colabfold_batch runs/shards/gpu5/input runs/outputs/gpu5 --msa-only
colabfold_batch runs/shards/gpu6/input runs/outputs/gpu6 --msa-only
colabfold_batch runs/shards/gpu7/input runs/outputs/gpu7 --msa-only
```

Parallel inference stage:

```bash
CUDA_VISIBLE_DEVICES=0 colabfold_batch runs/shards/gpu0/input runs/outputs/gpu0 --num-models 5 --num-recycle 3 &
CUDA_VISIBLE_DEVICES=1 colabfold_batch runs/shards/gpu1/input runs/outputs/gpu1 --num-models 5 --num-recycle 3 &
CUDA_VISIBLE_DEVICES=2 colabfold_batch runs/shards/gpu2/input runs/outputs/gpu2 --num-models 5 --num-recycle 3 &
CUDA_VISIBLE_DEVICES=3 colabfold_batch runs/shards/gpu3/input runs/outputs/gpu3 --num-models 5 --num-recycle 3 &
CUDA_VISIBLE_DEVICES=4 colabfold_batch runs/shards/gpu4/input runs/outputs/gpu4 --num-models 5 --num-recycle 3 &
CUDA_VISIBLE_DEVICES=5 colabfold_batch runs/shards/gpu5/input runs/outputs/gpu5 --num-models 5 --num-recycle 3 &
CUDA_VISIBLE_DEVICES=6 colabfold_batch runs/shards/gpu6/input runs/outputs/gpu6 --num-models 5 --num-recycle 3 &
CUDA_VISIBLE_DEVICES=7 colabfold_batch runs/shards/gpu7/input runs/outputs/gpu7 --num-models 5 --num-recycle 3 &
wait
```

If you want an all-local MSA path instead of the public server, the official ColabFold docs support MMseqs2 database setup and GPU-accelerated search, but that path is much heavier than your project needs because it requires extremely large databases and high-memory search nodes. For this project, I would not use it unless your network access to the public service is unreliable. citeturn12view0

The runtime/memory table below is a **planning estimate**, not a published benchmark. It is inferred from ColabFold’s one-GPU throughput paper, the official README’s sequence-length guidance, the L40S 48 GB memory spec, and cluster documentation noting that short sequences run in minutes while longer ones can run for hours. Use it for scheduling, not for claims in the paper. citeturn13search2turn12view0turn10search1turn20search14

| Length bin | Approx. inference time per target | Approx. peak VRAM | Notes |
|---|---:|---:|---|
| 70–100 aa | 3–6 min | 6–8 GB | very comfortable on L40S |
| 101–150 aa | 4–8 min | 8–10 GB | most short domains here |
| 151–220 aa | 6–12 min | 10–14 GB | still easy on L40S |
| 221–300 aa | 10–18 min | 14–18 GB | upper end of your core |
| 301–450 aa | 18–35 min | 18–24 GB | backup territory |
| 451–650 aa | 35–90 min | 24–36 GB | only long backup targets |

Because your **core 24** is overwhelmingly under 260 residues, the GPU inference stage should finish comfortably in a few wall-clock hours, even leaving slack for reruns of one or two awkward targets. The only real throughput bottleneck is the serial MSA step if you use the public server. The best scheduling plan is therefore: **one evening to preprocess and generate MSAs, one heavier GPU run, one evaluation pass, and then figures/paper writing**. citeturn12view0turn13search2turn10search1

## Evaluation pipeline

Use **US-align** as the primary structural comparer. The official repository documents simple compilation with `make` or `g++`, supports PDB/mmCIF input, and also provides package-manager installation. For interpretation, use **reference-normalized TM-score**, RMSD, aligned length, and ColabFold’s saved confidence JSON, which includes per-residue pLDDT and, when available, the full PAE matrix plus `max_pae`. TM-score values above about **0.5** usually indicate the same global topology; pLDDT above **90** is very high confidence and above **70** usually indicates a correct backbone; PAE is the correct way to judge confidence in **relative domain placement** rather than local fold confidence. citeturn15view0turn14search1turn14search2turn18view1turn25view0turn25view1

Install US-align:

```bash
# easiest
conda install -c bioconda usalign

# or compile latest
git clone https://github.com/pylelab/USalign.git
cd USalign
make
cp USalign /usr/local/bin/USalign
```

Single-pair command pattern:

```bash
USalign \
  runs/outputs/gpu0/T1025-D1_unrelaxed_rank_001_*.pdb \
  data/reference_pdbs/processed/T1025-D1_ref.pdb \
  > eval/tmp/T1025-D1_usalign.txt
```

What to compute for every core target:

- `tm_score_refnorm`: second TM-score reported by US-align when called as `predicted reference`
- `rmsd`
- `aligned_len`
- `mean_plddt`
- `median_plddt`
- `mean_pae`
- `median_pae`
- `max_pae`
- `prediction_file`
- `scores_json`
- `status`

Your master file should be `eval/results_master.csv`.

A runnable aggregation script can look like this:

```python
#!/usr/bin/env python3
import csv
import glob
import json
import os
import re
import subprocess
from pathlib import Path
import pandas as pd
import numpy as np

BENCHMARK_CSV = "benchmark/benchmark_core24.csv"
RUNS_ROOT = "runs/outputs"
RESULTS_CSV = "eval/results_master.csv"

def find_rank1_files(target_id: str):
    pdb_hits = glob.glob(f"{RUNS_ROOT}/gpu*/**/*{target_id}*unrelaxed*rank_001*.pdb", recursive=True)
    if not pdb_hits:
        pdb_hits = glob.glob(f"{RUNS_ROOT}/gpu*/**/*{target_id}*relaxed*rank_001*.pdb", recursive=True)
    json_hits = glob.glob(f"{RUNS_ROOT}/gpu*/**/*{target_id}*scores*rank_001*.json", recursive=True)
    pred_pdb = sorted(pdb_hits)[0] if pdb_hits else None
    score_json = sorted(json_hits)[0] if json_hits else None
    return pred_pdb, score_json

def parse_scores_json(score_json_path: str):
    if score_json_path is None or not os.path.exists(score_json_path):
        return dict(mean_plddt=np.nan, median_plddt=np.nan,
                    mean_pae=np.nan, median_pae=np.nan, max_pae=np.nan)
    with open(score_json_path) as f:
        obj = json.load(f)
    plddt = np.array(obj.get("plddt", []), dtype=float)
    pae = np.array(obj.get("pae", []), dtype=float) if "pae" in obj else np.array([])
    return dict(
        mean_plddt=float(np.mean(plddt)) if plddt.size else np.nan,
        median_plddt=float(np.median(plddt)) if plddt.size else np.nan,
        mean_pae=float(np.mean(pae)) if pae.size else np.nan,
        median_pae=float(np.median(pae)) if pae.size else np.nan,
        max_pae=float(obj.get("max_pae", np.nan))
    )

def run_usalign(pred_pdb: str, ref_pdb: str):
    cmd = ["USalign", pred_pdb, ref_pdb]
    txt = subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)

    tm_scores = re.findall(r"TM-score=\s*([0-9.]+)", txt)
    # US-align reports two TM-scores: normalized by structure1 and structure2.
    # We call it as predicted, reference, so use the SECOND score (reference-normalized).
    tm_ref = float(tm_scores[1]) if len(tm_scores) >= 2 else (float(tm_scores[0]) if tm_scores else np.nan)

    m = re.search(r"Aligned length=\s*(\d+),\s*RMSD=\s*([0-9.]+)", txt)
    aligned_len = int(m.group(1)) if m else np.nan
    rmsd = float(m.group(2)) if m else np.nan

    return dict(tm_score_refnorm=tm_ref, aligned_len=aligned_len, rmsd=rmsd, usalign_raw=txt)

def main():
    df = pd.read_csv(BENCHMARK_CSV)
    rows = []

    for _, r in df.iterrows():
        target_id = r["target_id"]
        ref_pdb = r["reference_pdb_path"]
        pred_pdb, score_json = find_rank1_files(target_id)

        out = {
            "target_id": target_id,
            "casp_category": r["casp_category"],
            "pdb_id": r["pdb_id"],
            "chain_id": r["chain_id"],
            "length": r["length"],
            "prediction_file": pred_pdb,
            "scores_json": score_json,
            "reference_pdb_path": ref_pdb,
            "status": "ok"
        }

        if pred_pdb is None:
            out["status"] = "missing_prediction"
            out.update(dict(tm_score_refnorm=np.nan, aligned_len=np.nan, rmsd=np.nan))
            out.update(parse_scores_json(score_json))
            rows.append(out)
            continue

        if not os.path.exists(ref_pdb):
            out["status"] = "missing_reference"
            out.update(dict(tm_score_refnorm=np.nan, aligned_len=np.nan, rmsd=np.nan))
            out.update(parse_scores_json(score_json))
            rows.append(out)
            continue

        try:
            out.update(run_usalign(pred_pdb, ref_pdb))
        except subprocess.CalledProcessError as e:
            out["status"] = "usalign_failed"
            out["usalign_raw"] = e.output
            out.update(dict(tm_score_refnorm=np.nan, aligned_len=np.nan, rmsd=np.nan))

        out.update(parse_scores_json(score_json))
        rows.append(out)

    out_df = pd.DataFrame(rows)
    Path("eval").mkdir(exist_ok=True)
    out_df.to_csv(RESULTS_CSV, index=False)
    print(f"Wrote {RESULTS_CSV} with {len(out_df)} rows")

if __name__ == "__main__":
    main()
```

The only preprocessing assumption in that script is that each `reference_pdb_path` already points to a **trimmed single-target processed reference structure**. That is the right design because it keeps the evaluator simple and reproducible.

## Experiments and paper structure

Your paper should not try to be “AlphaFold2 in full.” It should be a **focused replication-and-analysis paper** on a tractable CASP14 subset. The published AlphaFold and CASP14 results give you the right expectation: easier targets should perform best, but the striking result of CASP14 was that performance on difficult targets was still unusually strong, with only a modest falloff across difficulty categories compared with earlier CASPs. citeturn13search1turn24view0

### Overall accuracy

**Question.** Does your 24-target core reproduce the basic claim that AlphaFold2/ColabFold usually gets the overall fold right on released CASP14 monomer/domain targets?  

**Inputs.** `benchmark_core24.csv`, processed references, `results_master.csv`.  

**Command flow.**
```bash
python eval/scripts/aggregate_results.py
python eval/scripts/plot_results.py --kind overall --csv eval/results_master.csv --out eval/figures/fig_overall_accuracy.png
```

**Primary outputs.**
- median and mean `tm_score_refnorm`
- median and mean RMSD
- fraction with `TM-score >= 0.5`
- fraction with `RMSD <= 2.5 Å`
- ranked outlier list

**Plot specification.**
- Histogram of TM-score
- ECDF of TM-score
- Parallel histogram or ECDF of RMSD

**Interpretation guidance.**  
Use `TM-score >= 0.5` as the “same topology” line. In the paper text, say that this is a **topology-level success threshold**, not an atomic-accuracy threshold. Then relate your overall distribution qualitatively to the published CASP14 story: AlphaFold2’s CASP14 results were much stronger than previous methods and showed only a limited falloff even on harder targets. citeturn14search1turn14search2turn24view0turn13search1

### Difficulty-category comparison

**Question.** Does performance decrease in the expected order across official CASP14 categories?  

**Inputs.** `results_master.csv` plus the `casp_category` column.  

**Command flow.**
```bash
python eval/scripts/plot_results.py --kind by_category --csv eval/results_master.csv --out eval/figures/fig_by_category.png
python eval/scripts/stats_tests.py --csv eval/results_master.csv --group casp_category
```

**Primary outputs.**
- per-category median TM-score
- per-category median RMSD
- category-wise success rates at `TM-score >= 0.5`
- optional Kruskal–Wallis test and pairwise Mann–Whitney tests with FDR correction

**Plot specification.**
- boxplot of TM-score by category, with jittered points
- boxplot of RMSD by category
- stacked bar chart of success/failure at `TM-score >= 0.5`

**Interpretation guidance.**  
You should expect the best medians for TBM-easy, somewhat worse for TBM-hard, lower still for FM/TBM, and the lowest for FM. But the discussion should emphasize that the published CASP14 story was **not** “easy targets only”; the surprise was that the decline from easiest to hardest targets was much smaller than in previous CASPs. That is exactly the claim your subset should try to reproduce directionally. citeturn24view0

### Length versus accuracy

**Question.** Within your subset, does longer sequence length degrade performance?  

**Inputs.** `results_master.csv` columns `length`, `tm_score_refnorm`, `rmsd`.  

**Command flow.**
```bash
python eval/scripts/plot_results.py --kind length_vs_accuracy --csv eval/results_master.csv --out eval/figures/fig_length_vs_accuracy.png
```

**Primary outputs.**
- Spearman correlation between length and TM-score
- Spearman correlation between length and RMSD

**Plot specification.**
- scatter plot: x = length, y = TM-score
- scatter plot: x = length, y = RMSD
- simple fitted line or LOWESS smoothing if available

**Interpretation guidance.**  
Because your core benchmark intentionally avoids the extreme long-chain cases, you should expect this effect to be **weak to moderate**, not overwhelming. If the trend is shallow, say that the benchmark was deliberately curated to remove the most runtime-heavy long targets from the main analysis, so the remaining length range is relatively narrow. That is a feature, not a flaw: it makes the project feasible while still allowing a real analysis. citeturn6view0turn10search1

### pLDDT versus structural accuracy

**Question.** Is ColabFold’s internal confidence useful as a practical predictor of actual accuracy?  

**Inputs.** `results_master.csv` columns `mean_plddt`, `median_plddt`, `tm_score_refnorm`, `rmsd`, plus per-target PAE summaries.  

**Command flow.**
```bash
python eval/scripts/plot_results.py --kind confidence_vs_accuracy --csv eval/results_master.csv --out eval/figures/fig_confidence_vs_accuracy.png
```

**Primary outputs.**
- Pearson and Spearman correlation of mean pLDDT with TM-score
- Pearson and Spearman correlation of mean pLDDT with RMSD
- optional correlation of `max_pae` or mean PAE with RMSD for multi-segment/domain targets

**Plot specification.**
- scatter: x = mean pLDDT, y = TM-score
- scatter: x = mean pLDDT, y = RMSD
- optional highlight bands at pLDDT 70 and 90

**Interpretation guidance.**  
Your discussion should use the standard pLDDT thresholds: **>90** very high confidence, **70–90** usually correct backbone, **<50** often disorder or unreliable prediction. You should expect a positive relationship between mean pLDDT and actual structural accuracy, but not a perfect one. In particular, PAE matters when relative positioning across segments or domains is uncertain, because pLDDT is local while PAE captures inter-residue positional confidence. This is one of the best “extra insight” analyses in your project because it connects benchmark performance to real downstream use. citeturn25view0turn25view1

### Homolog-rich versus homolog-poor optional analysis

**Question.** Does AlphaFold/ColabFold benefit from stronger homologous structural information in the benchmark labels?  

**Operationalization.**
- **homolog-rich:** TBM-easy + TBM-hard
- **homolog-poor:** FM/TBM + FM

That grouping is justified directly from the official CASP difficulty definitions.  

**Inputs.** `results_master.csv` with the grouped label added.  

**Command flow.**
```bash
python eval/scripts/plot_results.py --kind homology_proxy --csv eval/results_master.csv --out eval/figures/fig_homology_proxy.png
```

**Primary outputs.**
- median TM-score in the two supergroups
- Mann–Whitney test
- effect size

**Plot specification.**
- two-group boxplot of TM-score
- bar chart of `TM-score >= 0.5` success rate

**Interpretation guidance.**  
Historically, models did much better when homologous structure information was available, and the official CASP14 overview still shows best performance in the easier categories. But the 2021 CASP14 message is that the difference is smaller than it used to be. If your benchmark shows a modest but real advantage for the homolog-rich group, that is exactly the kind of result you want. citeturn24view0

### Recommended figures and tables

These are the figures I would plan from the start, with near-final caption logic already in mind.

**Figure set**
- **Figure 1. Benchmark composition by CASP14 category and length.**  
  Caption idea: “Composition of the 24-target core benchmark used for local ColabFold replication, showing official CASP14 difficulty categories and evaluation-unit lengths.”
- **Figure 2. Overall structural accuracy on the core benchmark.**  
  Caption idea: “Distribution of reference-normalized TM-scores and RMSDs for the top-ranked ColabFold model on each benchmark target.”
- **Figure 3. Accuracy by official difficulty category.**  
  Caption idea: “Performance is strongest for TBM-easy targets and lower for FM targets, but many difficult targets remain fold-correct.”
- **Figure 4. Mean pLDDT versus actual accuracy.**  
  Caption idea: “ColabFold confidence correlates positively with actual structural accuracy, especially above the standard pLDDT confidence bands.”
- **Figure 5. Length versus accuracy.**  
  Caption idea: “Within this tractable benchmark, sequence length has at most a modest negative association with TM-score.”
- **Figure 6. Case studies.**  
  Use one high-accuracy case and one difficult case.  
  Recommended pair: **T1064-D1** as the strong case and **T1029-D1** as the difficult NMR-linked case. The CASP14 overview specifically highlights T1064 as an example of near-atomic agreement and flags T1029 among the low-agreement NMR cases. citeturn24view0

**Table set**
- **Table 1. Core benchmark definition.**
- **Table 2. Aggregate metrics by category.**
- **Table 3. Outlier analysis.**  
  Columns: target, category, TM-score, RMSD, mean pLDDT, max PAE, likely explanation.

### Suggested paper structure

This is what your paper is actually doing.

**Introduction**
- Why 3D structure prediction matters
- Why AlphaFold2 mattered scientifically
- Why CASP14 is the right replication environment
- Your specific replication question: can a local ColabFold pipeline reproduce the published qualitative pattern on a curated released-target subset? citeturn13search1turn13search2turn24view0

**Methods**
- Benchmark construction from official CASP14 evaluation units and released PDB structures
- Core/backup selection criteria
- Local ColabFold inference setup on 8×L40S
- Evaluation metrics: TM-score, RMSD, pLDDT, PAE
- Statistical summaries and group comparisons citeturn6view0turn12view0turn15view0turn25view0turn25view1

**Results**
- Overall accuracy
- Category comparison
- Length versus accuracy
- pLDDT versus actual accuracy
- Optional homolog-rich versus homolog-poor comparison

**Discussion**
- Where the subset agrees with the published AlphaFold/CASP14 story
- Which targets fail and why
- Why some difficult/NMR/dynamic or multimer-influenced targets are systematically harder
- Limits of using a released-structure subset instead of the original blind-prediction setting citeturn24view0turn13search1

**Conclusion**
- One paragraph: your subset supports a directional replication of the main AlphaFold2 claim, and your pLDDT analysis adds practical value.

### Prioritized sources to use

Use these in roughly this order.

1. **CASP14 domain definitions and classifications**  
2. **CASP14 target list and individual target pages**  
3. **ElofssonLab CASP14 target-to-PDB mapping README**  
4. **RCSB PDB entry pages and downloaded mmCIF files**  
5. **ColabFold official README and paper**  
6. **US-align official repository and TM-score interpretation sources**  
7. **AlphaFold Nature paper and CASP14 overview paper**  
8. **EMBL-EBI AlphaFold training pages for pLDDT and PAE** citeturn6view0turn1view1turn1view0turn12view0turn13search1turn13search2turn15view0turn25view0turn25view1

## Open questions and limitations

A few mappings remain practical rather than perfectly archival. The main one is **T1035-D1**, where the official PDB is clear but the exact subrange is not exposed in the primary mapping source used here; resolve it once by sequence matching against `6vr4` chain A and then freeze the trimmed reference and FASTA. A few other rows, especially `6ya2`, `6yj1`, and `6x6o`, should get a quick author-numbering check when you download the raw mmCIFs. That is normal dataset hygiene, not a conceptual problem. The key point is that the **benchmark design itself is settled**: use the 24-target core above, do the serial-MSA / parallel-inference execution plan, evaluate `rank_001`, and write the paper around the four main experiments listed here. citeturn6view0turn1view0turn15view0