#!/usr/bin/env python3
"""Render PyMOL structure overlays for case study slides.

Run from the project root with the pymol_render conda environment:
    conda run -n pymol_render python slides/render_structures.py
"""

import os
import subprocess
import tempfile

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
os.makedirs(OUTPUT_DIR, exist_ok=True)

CASES = [
    ("eval/case_studies/high_accuracy_T1025-D1_all.pml", "struct_high.png"),
    ("eval/case_studies/low_accuracy_T1043-D1_all.pml",  "struct_low.png"),
    ("eval/case_studies/misleading_confidence_T1029-D1_all.pml", "struct_misleading.png"),
]


def render(pml_rel: str, out_name: str) -> None:
    pml_path = os.path.join(PROJECT_ROOT, pml_rel)
    out_path = os.path.join(OUTPUT_DIR, out_name)

    with open(pml_path) as f:
        pml_content = f.read()

    pml_content += (
        "\nset ray_opaque_background, on"
        "\nbg_color white"
        "\nray 1200, 900"
        f"\npng {out_path}, dpi=150"
        "\nquit\n"
    )

    with tempfile.NamedTemporaryFile(mode="w", suffix=".pml", delete=False) as tmp:
        tmp.write(pml_content)
        tmp_path = tmp.name

    try:
        result = subprocess.run(
            ["pymol", "-c", tmp_path],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if os.path.exists(out_path):
            print(f"OK   {out_name}")
        else:
            print(f"FAIL {out_name}")
            print(result.stderr[-3000:])
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT {out_name}")
    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    for pml_rel, out_name in CASES:
        render(pml_rel, out_name)
    print("Done. Images written to:", OUTPUT_DIR)
