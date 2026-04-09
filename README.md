# FrameEdit

> **Extending GenHowTo + ShowHowTo:**  
> Generate the *n*'th frame from initial context frames, conditioned on a new
> action prompt, while preserving temporal and structural consistency.

---

## Table of Contents

1. [Overview](#overview)
2. [Repository Structure](#repository-structure)
3. [Quick Start](#quick-start)
   - [1. Create the Conda environment](#1-create-the-conda-environment)
   - [2. Clone external repos](#2-clone-external-repos)
   - [3. GPU sanity check](#3-gpu-sanity-check)
   - [4. Run smoke tests](#4-run-smoke-tests)
   - [5. Run the baseline CLI](#5-run-the-baseline-cli)
4. [External Repositories](#external-repositories)
5. [Configurations](#configurations)
6. [Roadmap](#roadmap)
7. [Troubleshooting](#troubleshooting)

---

## Overview

FrameEdit is a research scaffolding that integrates
[GenHowTo](https://github.com/soCzech/GenHowTo) and
[ShowHowTo](https://github.com/soCzech/ShowHowTo) under a single umbrella
repository.

**Phase 1 goal:** reproducible environment + end-to-end baseline pipeline that
can generate *something* given frames + prompt, so later phases can iterate
without fighting environment issues.

---

## Repository Structure

```
FrameEdit/
├── external/               # cloned external repos (NOT committed; see external/README.md)
│   ├── EXTERNAL_COMMITS.txt    # auto-generated SHAs (created by setup.sh)
│   └── README.md
├── env/
│   ├── environment.yml     # Conda environment (canonical)
│   └── requirements.txt    # pip alternative
├── scripts/
│   ├── setup.sh                    # clone repos, record SHAs, create outputs/
│   ├── sanity_check_gpu.py         # verify torch + CUDA + deps
│   ├── run_genhowto_smoke.sh       # GenHowTo smoke test
│   └── run_showhowto_smoke.sh      # ShowHowTo smoke test
├── baselines/
│   └── frame_gen_baseline.py       # deterministic baseline CLI
├── configs/
│   └── base.yaml                   # placeholder config (dataset, checkpoints, device, …)
├── outputs/                        # gitignored; all experiment outputs go here
└── README.md
```

---

## Quick Start

### 1. Create the Conda environment

```bash
conda env create -f env/environment.yml
conda activate frameedit
```

> **PyTorch / CUDA note:** the `environment.yml` targets CUDA 11.8 by default.
> If you have a newer GPU/driver (e.g., CUDA 12.1), edit
> `env/environment.yml` and change `pytorch-cuda=11.8` → `pytorch-cuda=12.1`
> before running the command above.

**pip alternative** (install PyTorch first per https://pytorch.org):
```bash
# Example for CUDA 11.8:
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install -r env/requirements.txt
```

---

### 2. Clone external repos

```bash
bash scripts/setup.sh
```

This will:
- Clone `soCzech/GenHowTo` → `external/GenHowTo/`
- Clone `soCzech/ShowHowTo` → `external/ShowHowTo/`
- Record commit SHAs to `external/EXTERNAL_COMMITS.txt`
- Create the `outputs/` directory tree

The script is **idempotent** — safe to re-run; it skips repos that are already
cloned.

---

### 3. GPU sanity check

```bash
python scripts/sanity_check_gpu.py
```

Expected output (example):
```
=== FrameEdit GPU / Environment Sanity Check ===

Python        : 3.10.x
PyTorch       : 2.1.x+cu118
CUDA available: True
GPU count     : 1
  GPU 0       : NVIDIA GeForce RTX 4090  (23.7 GB)

Optional imports:
  ✓ torchvision          0.16.x
  ✓ cv2                  4.8.x
  ...

✓ Sanity check passed.
```

To **fail if no CUDA** (e.g., in a CI pre-flight):
```bash
REQUIRE_CUDA=1 python scripts/sanity_check_gpu.py
```

---

### 4. Run smoke tests

These tests verify that the external repos can be imported without needing any
dataset or checkpoint:

```bash
bash scripts/run_genhowto_smoke.sh
bash scripts/run_showhowto_smoke.sh
```

Logs are written to `outputs/smoke/genhowto/` and `outputs/smoke/showhowto/`.

---

### 5. Run the baseline CLI

**From a directory of frames:**
```bash
python baselines/frame_gen_baseline.py \
    --frames_dir path/to/frames \
    --prompt "pick up the cup" \
    --n 24 \
    --output_dir outputs/baseline/run_001
```

**From a video file:**
```bash
python baselines/frame_gen_baseline.py \
    --video_path path/to/video.mp4 \
    --prompt "pour the water" \
    --n 30 \
    --output_dir outputs/baseline/run_002
```

**All options:**
```
--frames_dir   DIR    Directory containing context frames (sorted by filename)
--video_path   FILE   Video file to extract context frames from
--prompt       TEXT   Action/edit prompt
--n            INT    Target frame index to generate (0-based; clamped to last frame index)
--output_dir   DIR    Where to write outputs  [default: outputs/baseline/run]
--seed         INT    Random seed             [default: 0]
```

**Outputs in `<output_dir>/`:**
| File | Description |
|------|-------------|
| `generated.png` | Generated frame (last context frame + text overlay) |
| `context_grid.png` | Side-by-side grid of first / middle / last frames |
| `metadata.json` | Inputs, target index, seed, external repo SHAs |

---

## External Repositories

| Repo | Purpose | Cloned to |
|------|---------|-----------|
| [soCzech/GenHowTo](https://github.com/soCzech/GenHowTo) | Action/state transformation learning | `external/GenHowTo/` |
| [soCzech/ShowHowTo](https://github.com/soCzech/ShowHowTo) | Visual step-by-step instruction generation | `external/ShowHowTo/` |

Their contents are **never committed** to this repository.  
Pinned commit SHAs are stored in `external/EXTERNAL_COMMITS.txt` after running
`scripts/setup.sh`.

---

## Configurations

Edit `configs/base.yaml` to set:
- `dataset_root` — path to your frame dataset
- `checkpoints_root` — path to model checkpoints
- `default_output_dir` — where experiment outputs go
- `device` / `precision` — hardware settings
- `seed` — global random seed

---

## Roadmap

- [x] **Phase 1** — Repo scaffolding, environment, smoke tests, deterministic baseline
- [ ] **Phase 2** — Data pipeline (frame extraction, dataset loaders)
- [ ] **Phase 3** — Conditioning architecture (AR planner + diffusion generator)
- [ ] **Phase 4** — Temporal/structural consistency losses
- [ ] **Phase 5** — Training scripts (continuation + counterfactual editing)
- [ ] **Phase 6** — Evaluation suite (CLIP, LPIPS, identity consistency)
- [ ] **Phase 7** — Demo CLI + Gradio UI

---

## Troubleshooting

| Problem | Solution |
|---------|---------|
| `torch.cuda.is_available()` → `False` | Check that CUDA driver ≥ the version PyTorch was built for. |
| `pytorch-cuda=11.8` mismatch | Edit `env/environment.yml` to match your driver; re-create env. |
| `external/GenHowTo` missing | Run `bash scripts/setup.sh`. |
| `ffmpeg` not found | Install via `conda install -c conda-forge ffmpeg` or system package manager. |
| Dependency conflict between repos | Create separate envs per repo; smoke scripts activate the correct one. |
