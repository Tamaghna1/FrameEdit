#!/usr/bin/env python3
"""scripts/sanity_check_gpu.py

Prints torch version, CUDA availability, GPU name, and total VRAM.
Exits with code 1 if the environment variable REQUIRE_CUDA=1 and CUDA is not available.

Usage
-----
    python scripts/sanity_check_gpu.py

    # Fail if no CUDA:
    REQUIRE_CUDA=1 python scripts/sanity_check_gpu.py
"""

import os
import sys


def main() -> int:
    print("=== FrameEdit GPU / Environment Sanity Check ===\n")

    # ── Python ────────────────────────────────────────────────────────────────
    print(f"Python        : {sys.version}")

    # ── PyTorch ───────────────────────────────────────────────────────────────
    try:
        import torch
    except ImportError:
        print("ERROR: torch is not installed.")
        return 1

    print(f"PyTorch       : {torch.__version__}")

    # ── CUDA ─────────────────────────────────────────────────────────────────
    cuda_available = torch.cuda.is_available()
    print(f"CUDA available: {cuda_available}")

    if cuda_available:
        device_count = torch.cuda.device_count()
        print(f"GPU count     : {device_count}")
        for i in range(device_count):
            name = torch.cuda.get_device_name(i)
            total_mem_gb = torch.cuda.get_device_properties(i).total_memory / (1024 ** 3)
            print(f"  GPU {i}       : {name}  ({total_mem_gb:.1f} GB)")
    else:
        print("  No CUDA-capable GPU detected (CPU only).")

    # ── Optional heavy imports ────────────────────────────────────────────────
    optional_imports = [
        "torchvision",
        "torchaudio",
        "cv2",
        "PIL",
        "numpy",
        "transformers",
        "accelerate",
        "einops",
        "omegaconf",
        "hydra",
        "tqdm",
    ]
    print("\nOptional imports:")
    for module in optional_imports:
        try:
            m = __import__(module)
            version = getattr(m, "__version__", "?")
            print(f"  ✓ {module:<20} {version}")
        except ImportError:
            print(f"  ✗ {module:<20} NOT INSTALLED")

    # ── REQUIRE_CUDA guard ───────────────────────────────────────────────────
    require_cuda = os.environ.get("REQUIRE_CUDA", "0").strip() == "1"
    if require_cuda and not cuda_available:
        print("\n[FAIL] REQUIRE_CUDA=1 but CUDA is not available.")
        return 1

    print("\n✓ Sanity check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
