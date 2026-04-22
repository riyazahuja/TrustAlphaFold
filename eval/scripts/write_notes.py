#!/usr/bin/env python3
"""Write factual paper and slide notes from the finished result table."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def fmt(x: float) -> str:
    return "NA" if pd.isna(x) else f"{x:.3f}"


def main() -> None:
    df = pd.read_csv("eval/results_master.csv")
    ok = df[df["status"].eq("ok")].copy()
    success = float((ok["tm_score_refnorm"] >= 0.5).mean()) if len(ok) else float("nan")
    best = ok.sort_values("tm_score_refnorm", ascending=False).head(5)
    worst = ok.sort_values("tm_score_refnorm", ascending=True).head(5)
    agg = ok.groupby("casp_category").agg(
        n=("target_id", "count"),
        median_tm=("tm_score_refnorm", "median"),
        median_rmsd=("rmsd", "median"),
        mean_plddt=("mean_plddt", "mean"),
    )

    paper = Path("paper/results_notes.md")
    paper.parent.mkdir(parents=True, exist_ok=True)
    paper.write_text(
        "# Results Notes\n\n"
        f"- Successful predictions/evaluations: {len(ok)} of {len(df)} targets.\n"
        f"- Fraction with reference-normalized TM-score >= 0.5: {success:.3f}.\n"
        f"- Median TM-score: {fmt(ok['tm_score_refnorm'].median())}.\n"
        f"- Median RMSD: {fmt(ok['rmsd'].median())} Angstrom.\n\n"
        "## Methods Snapshot\n\n"
        "- Benchmark: 30 CASP14 target/domain candidates, with `benchmark_group` marking the original core targets versus extended long or multidomain targets.\n"
        "- Reference preprocessing: raw RCSB mmCIF files were aligned to CASP target sequences, then trimmed to resolved residues in each target/domain segment.\n"
        "- Prediction: ColabFold 1.6.1 / AlphaFold2 PTM ran locally on two RTX 6000 Ada GPUs with five models, three recycles, and pLDDT ranking.\n"
        "- MSA generation: ColabFold's public MMseqs2 MSA server was used serially; structure inference itself was local.\n"
        "- Main evaluation: US-align against processed references, using the second TM-score reported by US-align because predictions are passed as structure 1 and references as structure 2.\n\n"
        "## Aggregate Metrics By CASP Category\n\n"
        f"{agg.to_markdown()}\n\n"
        "## Highest TM-score Targets\n\n"
        f"{best[['target_id','benchmark_group','casp_category','tm_score_refnorm','rmsd','mean_plddt']].to_markdown(index=False)}\n\n"
        "## Lowest TM-score Targets\n\n"
        f"{worst[['target_id','benchmark_group','casp_category','tm_score_refnorm','rmsd','mean_plddt']].to_markdown(index=False)}\n\n"
        "## Suggested Figure Captions\n\n"
        "- Figure 1: Composition of the 30-target CASP14 benchmark by group, difficulty category, and domain length.\n"
        "- Figure 2: Overall distribution of top-ranked ColabFold structural accuracy measured by reference-normalized TM-score and RMSD.\n"
        "- Figure 3: Accuracy by official CASP14 difficulty category, including the extended long and multidomain targets.\n"
        "- Figure 4: Relationship between target length and structural accuracy.\n"
        "- Figure 5: Relationship between ColabFold mean pLDDT and actual structural accuracy against experimental references.\n"
        "\n## Case Study Files\n\n"
        "- High-accuracy example: `eval/case_studies/high_accuracy_T1025-D1*`.\n"
        "- Low-accuracy outlier: `eval/case_studies/low_accuracy_T1043-D1*`.\n"
        "- Long extended target: `eval/case_studies/long_extended_T1036s1-D1*`.\n\n"
        "## Limitations To State Explicitly\n\n"
        "- This is a directional local replication, not the original blind CASP14 evaluation.\n"
        "- Input FASTAs were built from resolved reference residues, so missing experimental residues are excluded from both prediction and evaluation.\n"
        "- The main run used no templates to reduce released-structure leakage, which differs from some full AlphaFold2 CASP14 settings.\n"
    )

    Path("paper/outline.md").write_text(
        "# Final Essay Outline\n\n"
        "1. Abstract: one paragraph with benchmark size, ColabFold setup, main TM-score/RMSD result, and confidence-analysis result.\n"
        "2. Introduction: protein structure prediction problem, AlphaFold2 breakthrough, CASP14 as replication setting.\n"
        "3. Methods: 30-target CASP14 benchmark, resolved-reference preprocessing, ColabFold settings, US-align metrics.\n"
        "4. Results: overall accuracy, difficulty categories, length trend, pLDDT-confidence trend, case studies.\n"
        "5. Discussion: agreement with AlphaFold2/CASP14 story, limitations from released structures/no-template policy, difficult outliers.\n"
        "6. Conclusion: concise claim about directional replication and practical confidence interpretation.\n"
    )

    Path("slides/outline.md").write_text(
        "# 10-Minute Presentation Outline\n\n"
        "1. Problem and why protein structure matters.\n"
        "2. What AlphaFold2/ColabFold does at a high level.\n"
        "3. CASP14 benchmark design and 30-target dataset.\n"
        "4. Local execution setup and evaluation metrics.\n"
        "5. Main accuracy results.\n"
        "6. Difficulty-category and length findings.\n"
        "7. pLDDT confidence analysis.\n"
        "8. One success case and one outlier.\n"
        "9. Limitations and takeaway.\n"
    )
    print(f"Wrote {paper}, paper/outline.md, and slides/outline.md")


if __name__ == "__main__":
    main()
