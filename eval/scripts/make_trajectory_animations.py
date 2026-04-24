#!/usr/bin/env python3
"""Create smooth, labeled recycle-trajectory animations for case-study targets."""

from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mpl_toolkits.mplot3d.art3d import Line3DCollection


TABLE_DIR = Path("eval/tables_animation")
OUTPUT_DIR = Path("eval/animations")
DEFAULT_TARGETS = "T1025-D1,T1043-D1,T1029-D1"
DEFAULT_PYMOL = Path("/home/riyaza/miniconda3/envs/pymol_render/bin/pymol")
CAPTION = (
    "Noisy walk between ColabFold recycle snapshots. "
    "Endpoints are true model outputs; in-between frames show a jittered discrete walk."
)


@dataclass
class AtomFrame:
    pdb_path: Path
    recycle_index: int
    atoms: list[str]
    coords: np.ndarray
    bfactors: np.ndarray
    ca_coords: np.ndarray
    plddt: np.ndarray
    pae: np.ndarray | None
    metrics: dict[str, float]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table-dir", type=Path, default=TABLE_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--targets", default=DEFAULT_TARGETS)
    parser.add_argument("--frames-between", type=int, default=int(os.environ.get("ANIM_FRAMES_BETWEEN", "12")))
    parser.add_argument("--noise-coord", type=float, default=float(os.environ.get("ANIM_NOISE_COORD", "0.4")),
                        help="Per-step noise (Å) on atom/CA coords in Brownian bridge walk")
    parser.add_argument("--noise-plddt", type=float, default=float(os.environ.get("ANIM_NOISE_PLDDT", "1.5")),
                        help="Per-step noise on per-residue pLDDT in Brownian bridge walk")
    parser.add_argument("--noise-pae", type=float, default=float(os.environ.get("ANIM_NOISE_PAE", "0.6")),
                        help="Per-step noise on PAE matrix in Brownian bridge walk")
    parser.add_argument("--noise-metric", type=float, default=float(os.environ.get("ANIM_NOISE_METRIC", "0.01")),
                        help="Per-step noise on scalar metrics in Brownian bridge walk")
    parser.add_argument("--noise-seed", type=int, default=int(os.environ.get("ANIM_NOISE_SEED", "42")))
    parser.add_argument("--fps", type=int, default=int(os.environ.get("ANIM_FPS", "24")))
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--molecule-renderer", choices=["auto", "pymol", "matplotlib"], default="auto")
    parser.add_argument("--pymol-exe", type=Path, default=DEFAULT_PYMOL)
    parser.add_argument("--keep-frames", action="store_true")
    parser.add_argument("--skip-existing", action="store_true")
    return parser.parse_args()


def split_targets(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def kabsch_transform(mobile: np.ndarray, target: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mobile_mean = mobile.mean(axis=0)
    target_mean = target.mean(axis=0)
    mobile_centered = mobile - mobile_mean
    target_centered = target - target_mean
    covariance = mobile_centered.T @ target_centered
    u, _, vt = np.linalg.svd(covariance)
    rotation = vt.T @ u.T
    if np.linalg.det(rotation) < 0:
        vt[-1, :] *= -1
        rotation = vt.T @ u.T
    return rotation, mobile_mean, target_mean


def apply_transform(coords: np.ndarray, rotation: np.ndarray, mobile_mean: np.ndarray, target_mean: np.ndarray) -> np.ndarray:
    return (coords - mobile_mean) @ rotation + target_mean


def parse_atom_records(path: Path) -> tuple[list[str], np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    lines = []
    coords = []
    bfactors = []
    ca_coords = []
    ca_bfactors = []
    for line in path.read_text(errors="ignore").splitlines():
        if not line.startswith("ATOM"):
            continue
        element = line[76:78].strip()
        atom_name = line[12:16].strip()
        if element == "H" or atom_name.startswith("H"):
            continue
        lines.append(line)
        coord = [float(line[30:38]), float(line[38:46]), float(line[46:54])]
        bfactor = float(line[60:66]) if line[60:66].strip() else math.nan
        coords.append(coord)
        bfactors.append(bfactor)
        if atom_name == "CA":
            ca_coords.append(coord)
            ca_bfactors.append(bfactor)
    return (
        lines,
        np.asarray(coords, dtype=float),
        np.asarray(bfactors, dtype=float),
        np.asarray(ca_coords, dtype=float),
        np.asarray(ca_bfactors, dtype=float),
    )


def load_npz(path: Any) -> tuple[np.ndarray | None, np.ndarray | None]:
    if not isinstance(path, str) or not path:
        return None, None
    npz_path = Path(path)
    if not npz_path.exists():
        return None, None
    with np.load(npz_path) as data:
        plddt = np.asarray(data["plddt"], dtype=float) if "plddt" in data else None
        pae = np.asarray(data["pae"], dtype=float) if "pae" in data else None
    return plddt, pae


def load_keyframes(target_df: pd.DataFrame) -> list[AtomFrame]:
    rows = target_df[target_df["snapshot_type"].eq("recycle") & target_df["status"].eq("ok")].copy()
    rows = rows.sort_values("recycle_index")
    if rows.empty:
        raise RuntimeError("No recycle snapshots available")
    reference = Path(str(rows.iloc[0]["reference_pdb_path"]))
    _, _, _, ref_ca, _ = parse_atom_records(reference)
    frames = []
    template_atom_count = None
    for _, row in rows.iterrows():
        pdb_path = Path(str(row["canonical_pdb"]))
        atom_lines, coords, bfactors, ca_coords, ca_bfactors = parse_atom_records(pdb_path)
        if template_atom_count is None:
            template_atom_count = len(atom_lines)
        if len(atom_lines) != template_atom_count:
            raise RuntimeError(f"Atom count changed across snapshots for {row['target_id']}")
        n_ca = min(len(ca_coords), len(ref_ca))
        if n_ca < 3:
            raise RuntimeError(f"Too few CA atoms for alignment in {pdb_path}")
        rotation, mobile_mean, target_mean = kabsch_transform(ca_coords[:n_ca], ref_ca[:n_ca])
        aligned_coords = apply_transform(coords, rotation, mobile_mean, target_mean)
        aligned_ca = apply_transform(ca_coords, rotation, mobile_mean, target_mean)
        plddt, pae = load_npz(row.get("confidence_npz", ""))
        if plddt is None:
            plddt = ca_bfactors
        metrics = {}
        for key in ("tm_score", "rmsd", "mean_plddt", "mean_pae", "ptm", "ranking_confidence"):
            metrics[key] = float(row[key]) if key in row and not pd.isna(row[key]) else math.nan
        frames.append(
            AtomFrame(
                pdb_path=pdb_path,
                recycle_index=int(row["recycle_index"]),
                atoms=atom_lines,
                coords=aligned_coords,
                bfactors=bfactors,
                ca_coords=aligned_ca,
                plddt=np.asarray(plddt, dtype=float),
                pae=pae,
                metrics=metrics,
            )
        )
    return frames


def _lerp_array(a: np.ndarray | None, b: np.ndarray | None, t: float) -> np.ndarray | None:
    if a is None or b is None:
        return a if b is None else b
    n0 = min(a.shape[0], b.shape[0])
    if a.ndim == 1:
        return (1 - t) * a[:n0] + t * b[:n0]
    n1 = min(a.shape[1], b.shape[1])
    return (1 - t) * a[:n0, :n1] + t * b[:n0, :n1]


def _brownian_bridge(rng: np.random.Generator, n_steps: int, step_noise: float, shape: tuple[int, ...]) -> np.ndarray:
    """Return an (n_steps+1, *shape) array: correlated walk that is exactly 0 at indices 0 and n_steps."""
    increments = rng.normal(0.0, step_noise, (n_steps + 1,) + shape)
    increments[0] = 0.0
    W = np.cumsum(increments, axis=0)
    # Subtract linear ramp so W[0] and W[n_steps] are both 0
    ramp = np.linspace(0.0, 1.0, n_steps + 1)
    for _ in shape:
        ramp = ramp[:, np.newaxis]
    return W - ramp * W[n_steps : n_steps + 1]


def noisy_walk_frames(
    keyframes: list[AtomFrame],
    frames_between: int,
    noise_coord: float = 0.4,
    noise_plddt: float = 1.5,
    noise_pae: float = 0.6,
    noise_metric: float = 0.01,
    rng_seed: int = 42,
) -> list[dict[str, Any]]:
    """Biased random walk between keyframes via Brownian bridge.

    Each frame is a small correlated step from the previous one (not an independent sample),
    drifting linearly toward the next keyframe and landing exactly on the true value.
    """
    rng = np.random.default_rng(rng_seed)
    frames: list[dict[str, Any]] = []

    for idx in range(len(keyframes) - 1):
        left = keyframes[idx]
        right = keyframes[idx + 1]
        N = frames_between

        coord_bridge = _brownian_bridge(rng, N, noise_coord, left.coords.shape)
        ca_bridge = _brownian_bridge(rng, N, noise_coord, left.ca_coords.shape)
        bf_bridge = _brownian_bridge(rng, N, noise_plddt * 0.5, left.bfactors.shape)

        n_plddt = min(len(left.plddt), len(right.plddt)) if left.plddt is not None and right.plddt is not None else 0
        plddt_bridge = _brownian_bridge(rng, N, noise_plddt, (n_plddt,)) if n_plddt else None

        if left.pae is not None and right.pae is not None:
            n0 = min(left.pae.shape[0], right.pae.shape[0])
            n1 = min(left.pae.shape[1], right.pae.shape[1])
            pae_bridge = _brownian_bridge(rng, N, noise_pae, (n0, n1))
        else:
            pae_bridge = None

        # Per-metric scalar bridges
        metric_bridges: dict[str, np.ndarray | None] = {}
        for key in left.metrics:
            a, b = left.metrics[key], right.metrics[key]
            if not math.isnan(a) and not math.isnan(b):
                metric_bridges[key] = _brownian_bridge(rng, N, noise_metric, ())
            else:
                metric_bridges[key] = None

        for step in range(N):
            t = step / N

            coords = _lerp_array(left.coords, right.coords, t) + coord_bridge[step]
            ca_coords = _lerp_array(left.ca_coords, right.ca_coords, t) + ca_bridge[step]
            bfactors = np.clip(_lerp_array(left.bfactors, right.bfactors, t) + bf_bridge[step], 0.0, 100.0)

            plddt: np.ndarray | None
            if plddt_bridge is not None:
                plddt = np.clip(_lerp_array(left.plddt, right.plddt, t) + plddt_bridge[step], 0.0, 100.0)
            else:
                plddt = _lerp_array(left.plddt, right.plddt, t)

            pae: np.ndarray | None
            if pae_bridge is not None:
                base_pae = _lerp_array(left.pae, right.pae, t)
                pae = np.clip(base_pae + pae_bridge[step], 0.0, 30.0)
            else:
                pae = _lerp_array(left.pae, right.pae, t)

            metrics: dict[str, float] = {}
            for key in left.metrics:
                a, b = left.metrics[key], right.metrics[key]
                if not math.isnan(a) and not math.isnan(b) and metric_bridges[key] is not None:
                    metrics[key] = (1.0 - t) * a + t * b + float(metric_bridges[key][step])
                else:
                    metrics[key] = math.nan

            frames.append(
                {
                    "left_recycle": left.recycle_index,
                    "right_recycle": right.recycle_index,
                    "recycle_float": (1.0 - t) * left.recycle_index + t * right.recycle_index,
                    "alpha": t,
                    "atoms": left.atoms,
                    "coords": coords,
                    "bfactors": bfactors,
                    "ca_coords": ca_coords,
                    "plddt": plddt,
                    "pae": pae,
                    "metrics": metrics,
                    "is_real_snapshot": step == 0,
                }
            )

    last = keyframes[-1]
    frames.append(
        {
            "left_recycle": last.recycle_index,
            "right_recycle": last.recycle_index,
            "recycle_float": float(last.recycle_index),
            "alpha": 1.0,
            "atoms": last.atoms,
            "coords": last.coords,
            "bfactors": last.bfactors,
            "ca_coords": last.ca_coords,
            "plddt": last.plddt,
            "pae": last.pae,
            "metrics": last.metrics,
            "is_real_snapshot": True,
        }
    )
    return frames


def format_atom(line: str, coord: np.ndarray, bfactor: float) -> str:
    occupancy = line[54:60] if len(line) >= 60 else "  1.00"
    tail = line[66:] if len(line) > 66 else ""
    return f"{line[:30]}{coord[0]:8.3f}{coord[1]:8.3f}{coord[2]:8.3f}{occupancy}{bfactor:6.2f}{tail}"


def write_interpolated_pdbs(frames: list[dict[str, Any]], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for idx, frame in enumerate(frames):
        path = out_dir / f"interp_{idx:04d}.pdb"
        lines = [format_atom(line, coord, bfactor) for line, coord, bfactor in zip(frame["atoms"], frame["coords"], frame["bfactors"])]
        path.write_text("\n".join(lines) + "\nEND\n")
        paths.append(path)
    return paths


def pymol_available(pymol_exe: Path) -> bool:
    return pymol_exe.exists() or shutil.which(str(pymol_exe)) is not None or shutil.which("pymol") is not None


def resolve_pymol(pymol_exe: Path) -> str:
    if pymol_exe.exists():
        return str(pymol_exe)
    return shutil.which(str(pymol_exe)) or shutil.which("pymol") or str(pymol_exe)


def write_pymol_script(target: str, ref_path: Path, pdb_paths: list[Path], png_dir: Path, script_path: Path) -> None:
    frame_list = "[" + ",".join(repr(str(path.resolve())) for path in pdb_paths) + "]"
    script_path.write_text(
        f"""from pymol import cmd
import os

cmd.reinitialize()
cmd.set('internal_gui', 0)
cmd.set('ray_opaque_background', 0)
cmd.bg_color('white')
cmd.load({str(ref_path.resolve())!r}, 'reference')
cmd.hide('everything', 'all')
cmd.show('cartoon', 'reference')
cmd.color('gray80', 'reference')
cmd.set('cartoon_transparency', 0.58, 'reference')
for idx, path in enumerate({frame_list}, start=1):
    cmd.load(path, 'prediction', state=idx)
cmd.show('cartoon', 'prediction')
cmd.set('cartoon_fancy_helices', 1)
cmd.set('cartoon_smooth_loops', 1)
cmd.set('cartoon_flat_sheets', 0)
cmd.set('ambient', 0.42)
cmd.set('spec_reflect', 0.18)
cmd.set('ray_trace_mode', 1)
cmd.spectrum('b', 'red_yellow_green_cyan_blue', 'prediction', 0, 100)
cmd.orient('reference or prediction')
cmd.zoom('reference or prediction', 7)
os.makedirs({str(png_dir.resolve())!r}, exist_ok=True)
for idx in range(1, {len(pdb_paths)} + 1):
    cmd.frame(idx)
    cmd.png(os.path.join({str(png_dir.resolve())!r}, f'molecule_{{idx - 1:04d}}.png'), width=1150, height=900, dpi=150, ray=1)
cmd.quit()
"""
    )


def render_pymol_frames(target: str, ref_path: Path, pdb_paths: list[Path], png_dir: Path, pymol_exe: Path) -> bool:
    existing = sorted(png_dir.glob("molecule_*.png"))
    if len(existing) == len(pdb_paths):
        print(f"Reusing {len(existing)} existing PyMOL molecule frames for {target}")
        return True
    script_path = png_dir.parent / f"{target}_render_pymol.py"
    write_pymol_script(target, ref_path, pdb_paths, png_dir, script_path)
    cmd = [resolve_pymol(pymol_exe), "-cq", str(script_path)]
    try:
        subprocess.run(cmd, check=True)
    except Exception as exc:
        print(f"PyMOL render failed for {target}: {exc}. Falling back to matplotlib molecule panel.")
        return False
    return len(list(png_dir.glob("molecule_*.png"))) == len(pdb_paths)


def metric_series(keyframes: list[AtomFrame], name: str) -> tuple[list[int], list[float]]:
    xs = [frame.recycle_index for frame in keyframes]
    ys = [frame.metrics.get(name, math.nan) for frame in keyframes]
    return xs, ys


def set_3d_equal(ax: Any, coords: np.ndarray, ref_coords: np.ndarray) -> None:
    all_coords = np.vstack([coords, ref_coords])
    center = all_coords.mean(axis=0)
    span = max(float(np.ptp(all_coords[:, axis])) for axis in range(3))
    radius = span / 2 + 3
    ax.set_xlim(center[0] - radius, center[0] + radius)
    ax.set_ylim(center[1] - radius, center[1] + radius)
    ax.set_zlim(center[2] - radius, center[2] + radius)


def draw_matplotlib_molecule(ax: Any, frame: dict[str, Any], ref_ca: np.ndarray) -> None:
    coords = frame["ca_coords"]
    ax.plot(ref_ca[:, 0], ref_ca[:, 1], ref_ca[:, 2], color="#9a9a9a", linewidth=2.0, alpha=0.45)
    if len(coords) >= 2:
        segments = np.stack([coords[:-1], coords[1:]], axis=1)
        colors = frame["plddt"][:-1] if frame["plddt"] is not None and len(frame["plddt"]) >= len(coords) else np.full(len(segments), 75)
        collection = Line3DCollection(segments, cmap="turbo", norm=plt.Normalize(0, 100), linewidth=4.0)
        collection.set_array(colors)
        ax.add_collection3d(collection)
    set_3d_equal(ax, coords, ref_ca)
    ax.view_init(elev=18, azim=-58)
    ax.set_axis_off()


def compose_dashboard(
    target: str,
    frames: list[dict[str, Any]],
    keyframes: list[AtomFrame],
    ref_ca: np.ndarray,
    molecule_png_dir: Path | None,
    out_dir: Path,
    width: int,
    height: int,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    max_recycle = max(frame.recycle_index for frame in keyframes)
    for idx, frame in enumerate(frames):
        fig = plt.figure(figsize=(width / 160, height / 160), dpi=160, facecolor="white")
        grid = fig.add_gridspec(
            4,
            4,
            width_ratios=[1.25, 1.25, 0.95, 0.95],
            height_ratios=[1.0, 1.0, 0.72, 0.24],
            wspace=0.32,
            hspace=0.68,
        )

        if molecule_png_dir is not None:
            ax_mol = fig.add_subplot(grid[:3, :2])
            img = plt.imread(molecule_png_dir / f"molecule_{idx:04d}.png")
            ax_mol.imshow(img)
            ax_mol.set_axis_off()
        else:
            ax_mol = fig.add_subplot(grid[:3, :2], projection="3d")
            draw_matplotlib_molecule(ax_mol, frame, ref_ca)
        ax_mol.set_title(f"{target}: ColabFold Recycle Morph", fontsize=14, weight="bold", pad=8)

        ax_pae = fig.add_subplot(grid[0, 2:])
        pae = frame["pae"]
        if pae is not None:
            im = ax_pae.imshow(pae, cmap="magma_r", vmin=0, vmax=30, interpolation="nearest")
            plt.colorbar(im, ax=ax_pae, fraction=0.046, pad=0.02, label="PAE")
        ax_pae.set_title("Predicted Aligned Error", fontsize=11)
        ax_pae.set_xlabel("Residue")
        ax_pae.set_ylabel("Residue")

        ax_plddt = fig.add_subplot(grid[1, 2:])
        plddt = frame["plddt"]
        if plddt is not None:
            ax_plddt.plot(np.arange(1, len(plddt) + 1), plddt, color="#255c99", linewidth=1.5)
            ax_plddt.fill_between(np.arange(1, len(plddt) + 1), plddt, 0, color="#8db7dd", alpha=0.35)
        ax_plddt.set_ylim(0, 100)
        ax_plddt.set_title("pLDDT Track", fontsize=11)
        ax_plddt.set_xlabel("Residue")
        ax_plddt.set_ylabel("pLDDT")

        ax_metrics = fig.add_subplot(grid[2, 2:])
        for metric, color, label in [
            ("tm_score", "#2f6f4e", "TM"),
            ("mean_plddt", "#255c99", "pLDDT/100"),
            ("mean_pae", "#9c3b3b", "PAE/30"),
        ]:
            xs, ys = metric_series(keyframes, metric)
            if metric == "mean_plddt":
                ys = [y / 100 if not math.isnan(y) else math.nan for y in ys]
            elif metric == "mean_pae":
                ys = [y / 30 if not math.isnan(y) else math.nan for y in ys]
            ax_metrics.plot(xs, ys, marker="o", color=color, linewidth=1.6, label=label)
        ax_metrics.axvline(frame["recycle_float"], color="black", linestyle="--", linewidth=1.0, alpha=0.6)
        ax_metrics.set_xlim(0, max_recycle)
        ax_metrics.set_ylim(0, 1.05)
        ax_metrics.set_title("Accuracy and Confidence Trajectory", fontsize=11)
        ax_metrics.set_xlabel("Recycle")
        ax_metrics.legend(loc="lower right", fontsize=8, ncols=3)

        ax_text = fig.add_subplot(grid[2, :2])
        ax_text.set_axis_off()
        metrics = frame["metrics"]
        text = (
            f"Recycle position: {frame['recycle_float']:.2f}\n"
            f"TM-score: {metrics.get('tm_score', math.nan):.3f}\n"
            f"RMSD: {metrics.get('rmsd', math.nan):.2f} A\n"
            f"Mean pLDDT: {metrics.get('mean_plddt', math.nan):.1f}\n"
            f"Mean PAE: {metrics.get('mean_pae', math.nan):.1f}\n"
            f"pTM: {metrics.get('ptm', math.nan):.3f}"
        )
        ax_text.text(0.02, 0.98, text, va="top", ha="left", fontsize=11.5, linespacing=1.22)
        ax_text.text(
            0.48,
            0.98,
            "Prediction colored by pLDDT\nReference is gray/transparent",
            va="top",
            ha="left",
            fontsize=10.5,
            color="#555555",
            linespacing=1.25,
        )

        ax_timeline = fig.add_subplot(grid[3, :])
        ax_timeline.set_xlim(0, max_recycle)
        ax_timeline.set_ylim(0, 1)
        ax_timeline.hlines(0.52, 0, max_recycle, color="#777777", linewidth=2)
        xs = [frame.recycle_index for frame in keyframes]
        ax_timeline.scatter(xs, [0.52] * len(xs), s=28, color="#333333", zorder=3)
        ax_timeline.scatter([frame["recycle_float"]], [0.52], s=110, color="#d95f02", zorder=4)
        for x in xs:
            if x in {0, max_recycle} or x % 3 == 0:
                label = "Final/R12" if x == max_recycle else f"R{x}"
                ax_timeline.text(x, 0.08, label, ha="center", va="bottom", fontsize=8)
        ax_timeline.set_axis_off()
        fig.text(0.5, 0.016, CAPTION, ha="center", va="bottom", fontsize=9, color="#444444")

        frame_path = out_dir / f"dashboard_{idx:04d}.png"
        fig.savefig(frame_path)
        plt.close(fig)
        paths.append(frame_path)
    return paths


def encode_video(frame_dir: Path, output_mp4: Path, fps: int) -> None:
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(frame_dir / "dashboard_%04d.png"),
        "-vf",
        "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output_mp4),
    ]
    subprocess.run(cmd, check=True)


def write_pymol_viewer_pml(target: str, ref_path: Path, pdb_paths: list[Path], out_path: Path) -> None:
    out_path.write_text(
        "\n".join(
            [
                "reinitialize",
                f"load {ref_path.resolve()}, reference",
                "hide everything",
                "show cartoon, reference",
                "color gray80, reference",
                "set cartoon_transparency, 0.58, reference",
                *[f"load {path.resolve()}, prediction, state={idx}" for idx, path in enumerate(pdb_paths, start=1)],
                "show cartoon, prediction",
                "spectrum b, red_yellow_green_cyan_blue, prediction, 0, 100",
                "orient reference or prediction",
                "zoom reference or prediction, 7",
                f"mset 1 x{len(pdb_paths)}",
                f"mpng {target}_pymol_frame",
            ]
        )
        + "\n"
    )


def main() -> None:
    args = parse_args()
    trajectory = pd.read_csv(args.table_dir / "trajectory_results.csv")
    targets = split_targets(args.targets)
    renderer = args.molecule_renderer
    if renderer == "auto":
        renderer = "pymol" if pymol_available(args.pymol_exe) else "matplotlib"
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for target in targets:
        target_dir = args.output_dir / target
        mp4_path = target_dir / f"{target}_recycle_morph_dashboard.mp4"
        if args.skip_existing and mp4_path.exists():
            print(f"Skipping existing animation {mp4_path}")
            continue
        target_df = trajectory[trajectory["target_id"].eq(target)].copy()
        if target_df.empty:
            print(f"No trajectory rows for {target}; skipping")
            continue
        final_rows = target_df[target_df["snapshot_type"].eq("final") & target_df["status"].eq("ok")]
        if not final_rows.empty:
            model_id = int(final_rows.sort_values("tm_score", ascending=False).iloc[0]["model_id"])
            target_df = target_df[target_df["model_id"].eq(model_id)]
        keyframes = load_keyframes(target_df)
        frames = noisy_walk_frames(
            keyframes,
            args.frames_between,
            noise_coord=args.noise_coord,
            noise_plddt=args.noise_plddt,
            noise_pae=args.noise_pae,
            noise_metric=args.noise_metric,
            rng_seed=args.noise_seed,
        )
        ref_path = Path(str(target_df.iloc[0]["reference_pdb_path"]))
        _, _, _, ref_ca, _ = parse_atom_records(ref_path)
        pdb_dir = target_dir / "interpolated_pdbs"
        pdb_paths = write_interpolated_pdbs(frames, pdb_dir)
        write_pymol_viewer_pml(target, ref_path, pdb_paths, target_dir / f"{target}_interpolated_view.pml")

        molecule_png_dir = target_dir / "molecule_frames"
        rendered_with_pymol = False
        if renderer == "pymol":
            rendered_with_pymol = render_pymol_frames(target, ref_path, pdb_paths, molecule_png_dir, args.pymol_exe)
        dashboard_dir = target_dir / "dashboard_frames"
        compose_dashboard(
            target,
            frames,
            keyframes,
            ref_ca,
            molecule_png_dir if rendered_with_pymol else None,
            dashboard_dir,
            args.width,
            args.height,
        )
        encode_video(dashboard_dir, mp4_path, args.fps)
        if not args.keep_frames:
            shutil.rmtree(dashboard_dir, ignore_errors=True)
            if not rendered_with_pymol:
                shutil.rmtree(molecule_png_dir, ignore_errors=True)
        print(f"Wrote {mp4_path}")


if __name__ == "__main__":
    main()
