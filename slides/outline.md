# 15-Minute Scientific Talk Outline

1. Title: Beyond Final Accuracy.
2. Motivation: sequence, structure, and biological function.
3. Research question: accuracy plus trustworthiness.
4. AlphaFold2/ColabFold mechanism: sequence, MSA, Evoformer, structure module, recycling, pLDDT/PAE.
5. Benchmark: 30 curated CASP14-derived targets, all used in aggregate analysis.
6. Pipeline: reference preprocessing, ColabFold inference, US-align evaluation, diagnostics.
7. Trajectory instrumentation: 600 recycle structures, 150 final PDBs, 750 confidence files.
8. Result 1: final accuracy, 29/30 topology-level successes.
9. Result 2: CASP difficulty and MSA depth explain much of the variance.
10. Result 3: recycling improves mean TM-score but behaves heterogeneously.
11. Result 4: rank_001 is usually close, but often not the true best-of-5 model.
12. Result 5: pLDDT is useful locally, with high-confidence global failure modes.
13. Case studies: T1025-D1 success, T1043-D1 failure, T1029-D1 high-confidence mismatch.
14. Takeaways: predictions should be treated as confidence-scored outputs, not single unquestionable structures.

Backups cover AlphaFold2 terms, exact inference settings, metric definitions, reference preprocessing, runtime, and the full target table.
