# Results Notes

- Successful predictions/evaluations: 30 of 30 targets.
- Fraction with reference-normalized TM-score >= 0.5: 0.967.
- Median TM-score: 0.862.
- Median RMSD: 2.080 Angstrom.

## Methods Snapshot

- Benchmark: 30 CASP14 target/domain candidates, with `benchmark_group` marking the original core targets versus extended long or multidomain targets.
- Reference preprocessing: raw RCSB mmCIF files were aligned to CASP target sequences, then trimmed to resolved residues in each target/domain segment.
- Prediction: ColabFold 1.6.1 / AlphaFold2 PTM ran locally on two RTX 6000 Ada GPUs with five models, three recycles, and pLDDT ranking.
- MSA generation: ColabFold's public MMseqs2 MSA server was used serially; structure inference itself was local.
- Main evaluation: US-align against processed references, using the second TM-score reported by US-align because predictions are passed as structure 1 and references as structure 2.

## Aggregate Metrics By CASP Category

| casp_category   |   n |   median_tm |   median_rmsd |   mean_plddt |
|:----------------|----:|------------:|--------------:|-------------:|
| FM              |  13 |    0.82517  |         2.47  |      76.4963 |
| FM/TBM          |   4 |    0.891525 |         1.42  |      87.4187 |
| MultiDom        |   2 |    0.813695 |         2.845 |      87.2792 |
| TBM-easy        |   4 |    0.95381  |         1.25  |      90.2689 |
| TBM-hard        |   7 |    0.86945  |         1.98  |      88.9601 |

## Highest TM-score Targets

| target_id   | benchmark_group   | casp_category   |   tm_score_refnorm |   rmsd |   mean_plddt |
|:------------|:------------------|:----------------|-------------------:|-------:|-------------:|
| T1025-D1    | core              | TBM-easy        |            0.98906 |   0.7  |      95.1263 |
| T1056-D1    | core              | TBM-hard        |            0.97414 |   0.88 |      95.3691 |
| T1082-D1    | core              | FM/TBM          |            0.973   |   0.53 |      93.9503 |
| T1046s2-D1  | core              | TBM-hard        |            0.966   |   0.88 |      92.4472 |
| T1024-D2    | core              | TBM-easy        |            0.96192 |   1.18 |      89.1667 |

## Lowest TM-score Targets

| target_id   | benchmark_group   | casp_category   |   tm_score_refnorm |   rmsd |   mean_plddt |
|:------------|:------------------|:----------------|-------------------:|-------:|-------------:|
| T1043-D1    | core              | FM              |            0.31255 |   5.05 |      37.9193 |
| T1029-D1    | core              | FM              |            0.52943 |   4.16 |      94.9522 |
| T1040-D1    | core              | FM              |            0.60333 |   3.2  |      67.0428 |
| T1042-D1    | extended          | FM              |            0.64863 |   4.56 |      70.2267 |
| T1030-D1    | core              | TBM-hard        |            0.65342 |   3.94 |      93.588  |

## Suggested Figure Captions

- Figure 1: Composition of the 30-target CASP14 benchmark by group, difficulty category, and domain length.
- Figure 2: Overall distribution of top-ranked ColabFold structural accuracy measured by reference-normalized TM-score and RMSD.
- Figure 3: Accuracy by official CASP14 difficulty category, including the extended long and multidomain targets.
- Figure 4: Relationship between target length and structural accuracy.
- Figure 5: Relationship between ColabFold mean pLDDT and actual structural accuracy against experimental references.

## Case Study Files

- High-accuracy example: `eval/case_studies/high_accuracy_T1025-D1*`.
- Low-accuracy outlier: `eval/case_studies/low_accuracy_T1043-D1*`.
- Long extended target: `eval/case_studies/long_extended_T1036s1-D1*`.

## Limitations To State Explicitly

- This is a directional local replication, not the original blind CASP14 evaluation.
- Input FASTAs were built from resolved reference residues, so missing experimental residues are excluded from both prediction and evaluation.
- The main run used no templates to reduce released-structure leakage, which differs from some full AlphaFold2 CASP14 settings.
