# 15-Minute Scientific Talk Outline

1. Title: Beyond Final Accuracy.
2. Motivation: structure links sequence to mechanism, but prediction needs reliability diagnostics.
3. Research question plus core contributions/takeaways.
4. AlphaFold2/ColabFold mechanism: sequence, MSA, Evoformer, structure module, recycling, pLDDT/PAE, using the published architecture schematic.
5. Methods: 30-target benchmark table/distribution plus simplified evaluation workflow.
6. Metrics: rigorous definitions of TM-score, RMSD, pLDDT, PAE, Neff, and MSA depth.
7. Result 1: final accuracy, 29/30 topology-level successes.
8. Result 2: CASP difficulty and MSA depth explain much of the variance.
9. Result 3: recycling improves mean TM-score but behaves heterogeneously.
10. Result 4: rank_001 is usually close, but often not the true best-of-5 model.
11. Result 5: pLDDT is directionally informative in pooled local-error calibration.
12. Case studies: T1025-D1 success, T1043-D1 failure, T1029-D1 high-confidence mismatch.
13. Video demo pause: show recycle trajectory animations.
14. Limitations and future work.

Backups cover the Evoformer block schematic, exact inference settings, reference preprocessing, runtime, and the full target table.
