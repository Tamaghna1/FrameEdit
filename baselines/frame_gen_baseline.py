#!/usr/bin/env python3
"""baselines/frame_gen_baseline.py

Deterministic frame-generation baseline for FrameEdit.

Given a set of context frames (and an optional action prompt), it:
  1. Loads frames from --frames_dir OR extracts them from --video_path.
  2. Selects target index = min(--n, last_frame_index).
  3. Produces a "generated" frame by copying the last context frame and
     overlaying deterministic text (prompt + target index) so the output is
     visibly distinct.
  4. Saves:
       <output_dir>/generated.png        — the generated frame
       <output_dir>/context_grid.png     — grid of first/middle/last frames
       <output_dir>/metadata.json        — inputs + external repo SHAs

Usage examples
--------------
# From a directory of frames:
    python baselines/frame_gen_baseline.py \\
        --frames_dir path/to/frames \\
        --prompt "pick up the cup" \\
        --n 24 \\
        --output_dir outputs/baseline/run_001

# From a video file:
    python baselines/frame_gen_baseline.py \\
        --video_path path/to/video.mp4 \\
        --prompt "pour the water" \\
        --n 30 \\
        --output_dir outputs/baseline/run_002

# With fixed seed and custom output dir:
    python baselines/frame_gen_baseline.py \\
        --frames_dir frames/ --prompt "step 3" --n 10 --seed 42 \\
        --output_dir outputs/baseline/seed42
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
from pathlib import Path
from typing import List, Optional

# ── PIL is the only hard dependency for image I/O + text overlay ──────────────
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("ERROR: Pillow is required.  pip install Pillow")


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}


def load_frames_from_dir(frames_dir: Path) -> List[Image.Image]:
    """Return a sorted list of PIL images from a directory."""
    paths = sorted(
        p for p in frames_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS
    )
    if not paths:
        sys.exit(f"ERROR: No image files found in {frames_dir}")
    return [Image.open(p).convert("RGB") for p in paths]


def extract_frames_with_ffmpeg(video_path: Path, out_dir: Path) -> bool:
    """Try to extract frames using ffmpeg.  Returns True on success."""
    if shutil.which("ffmpeg") is None:
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-i", str(video_path),
        "-q:v", "2",   # JPEG quality scale: 1 (best) – 31 (worst); 2 = high quality
        str(out_dir / "frame_%06d.png"),
        "-loglevel", "error",
    ]
    result = subprocess.run(cmd, capture_output=True)
    return result.returncode == 0 and any(out_dir.iterdir())


def extract_frames_with_opencv(video_path: Path, out_dir: Path) -> bool:
    """Fallback: extract frames using OpenCV."""
    try:
        import cv2
    except ImportError:
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return False
    idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        cv2.imwrite(str(out_dir / f"frame_{idx:06d}.png"), frame)
        idx += 1
    cap.release()
    return idx > 0


def load_frames_from_video(video_path: Path, tmp_dir: Path) -> List[Image.Image]:
    """Extract frames from video (ffmpeg preferred, opencv fallback)."""
    frame_dir = tmp_dir / "extracted_frames"
    if extract_frames_with_ffmpeg(video_path, frame_dir):
        print(f"  Extracted frames with ffmpeg → {frame_dir}")
    elif extract_frames_with_opencv(video_path, frame_dir):
        print(f"  Extracted frames with OpenCV → {frame_dir}")
    else:
        sys.exit(
            "ERROR: Could not extract frames.  "
            "Install ffmpeg or opencv-python and try again."
        )
    return load_frames_from_dir(frame_dir)


def make_context_grid(frames: List[Image.Image], thumb_size: int = 256) -> Image.Image:
    """Create a side-by-side grid of first / middle / last context frames."""
    indices = [0, len(frames) // 2, len(frames) - 1]
    thumbs = [frames[idx].copy().resize((thumb_size, thumb_size)) for idx in indices]
    labels = [f"Frame {idx}" for idx in indices]

    grid_w = thumb_size * len(thumbs)
    grid_h = thumb_size + 30  # extra space for label
    grid = Image.new("RGB", (grid_w, grid_h), color=(30, 30, 30))
    draw = ImageDraw.Draw(grid)

    for col, (thumb, label) in enumerate(zip(thumbs, labels)):
        x = col * thumb_size
        grid.paste(thumb, (x, 30))
        draw.text((x + 4, 6), label, fill=(220, 220, 220))

    return grid


def overlay_text(image: Image.Image, lines: List[str], seed: int) -> Image.Image:
    """Return a copy of *image* with deterministic text overlay."""
    rng = random.Random(seed)
    out = image.copy()
    draw = ImageDraw.Draw(out)

    # Semi-transparent dark banner at the bottom
    banner_h = min(80, out.height // 4)
    banner = Image.new("RGBA", (out.width, banner_h), (0, 0, 0, 180))
    out.paste(banner, (0, out.height - banner_h), banner)

    # Pick a deterministic colour from a small palette
    palette = [
        (255, 220, 50), (100, 220, 255), (200, 255, 100),
        (255, 120, 120), (200, 140, 255),
    ]
    colour = palette[rng.randint(0, len(palette) - 1)]

    y = out.height - banner_h + 6
    for line in lines:
        draw.text((8, y), line, fill=colour)
        y += 22

    return out


def read_external_commits(repo_root: Path) -> dict:
    """Parse external/EXTERNAL_COMMITS.txt if it exists."""
    commits_file = repo_root / "external" / "EXTERNAL_COMMITS.txt"
    commits: dict = {}
    if not commits_file.exists():
        return commits
    for line in commits_file.read_text().splitlines():
        line = line.strip()
        if line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        commits[key.strip()] = val.strip()
    return commits


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Deterministic frame-generation baseline for FrameEdit.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(__doc__ or ""),
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--frames_dir", type=Path,
        help="Directory containing context frames (sorted by filename).",
    )
    source.add_argument(
        "--video_path", type=Path,
        help="Video file to extract context frames from.",
    )
    parser.add_argument("--prompt", type=str, default="",
                        help="Action/edit prompt describing the target frame.")
    parser.add_argument("--n", type=int, default=1,
                        help="Target frame index to generate (0-based; clamped to last frame index).")
    parser.add_argument("--output_dir", type=Path, default=Path("outputs/baseline/run"),
                        help="Directory where outputs will be written.")
    parser.add_argument("--seed", type=int, default=0,
                        help="Random seed for deterministic output.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    random.seed(args.seed)

    t0 = time.time()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    # ── Locate repo root (for EXTERNAL_COMMITS.txt) ───────────────────────────
    repo_root = Path(__file__).resolve().parent.parent

    # ── Load context frames ───────────────────────────────────────────────────
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        if args.video_path is not None:
            print(f"Extracting frames from video: {args.video_path}")
            frames = load_frames_from_video(args.video_path, tmp_path)
        else:
            print(f"Loading frames from directory: {args.frames_dir}")
            frames = load_frames_from_dir(args.frames_dir)

        print(f"Loaded {len(frames)} context frame(s).")

        # ── Determine target index ─────────────────────────────────────────────
        last_idx = len(frames) - 1
        target_idx = min(args.n, last_idx)
        print(f"Target index (0-based, clamped): {target_idx}  (requested n={args.n})")

        # ── Generate output frame ──────────────────────────────────────────────
        # Baseline strategy: copy last frame + visible text overlay.
        base_frame = frames[last_idx].copy()
        label_lines = [
            f"[BASELINE] prompt: {args.prompt[:60]}" if args.prompt else "[BASELINE] no prompt",
            f"target idx: {target_idx}  |  seed: {args.seed}",
            f"context frames: {len(frames)}",
        ]
        generated = overlay_text(base_frame, label_lines, seed=args.seed)
        gen_path = args.output_dir / "generated.png"
        generated.save(gen_path)
        print(f"Saved generated frame → {gen_path}")

        # ── Context grid ───────────────────────────────────────────────────────
        grid = make_context_grid(frames)
        grid_path = args.output_dir / "context_grid.png"
        grid.save(grid_path)
        print(f"Saved context grid   → {grid_path}")

        # ── Metadata ──────────────────────────────────────────────────────────
        external_commits = read_external_commits(repo_root)
        metadata = {
            "prompt": args.prompt,
            "n_requested": args.n,
            "target_idx": target_idx,
            "seed": args.seed,
            "n_context_frames": len(frames),
            "source": str(args.video_path) if args.video_path else str(args.frames_dir),
            "output_dir": str(args.output_dir),
            "external_commits": external_commits,
            "elapsed_s": round(time.time() - t0, 3),
        }
        meta_path = args.output_dir / "metadata.json"
        meta_path.write_text(json.dumps(metadata, indent=2))
        print(f"Saved metadata       → {meta_path}")

    print("\n✓ Baseline complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
