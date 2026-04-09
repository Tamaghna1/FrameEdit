#!/usr/bin/env bash
# scripts/run_genhowto_smoke.sh
#
# Minimal smoke test for soCzech/GenHowTo.
# Does NOT require any dataset; verifies that the repo can be imported and
# key modules are accessible.
#
# Prerequisites:
#   - bash scripts/setup.sh   (clones the repo into external/GenHowTo)
#   - conda activate frameedit  (or another env with the required deps)
#
# Outputs are written to outputs/smoke/genhowto/
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GENHOWTO_DIR="${REPO_ROOT}/external/GenHowTo"
LOG_DIR="${REPO_ROOT}/outputs/smoke/genhowto"
LOG_FILE="${LOG_DIR}/smoke_$(date -u '+%Y%m%dT%H%M%S').log"

mkdir -p "${LOG_DIR}"

echo "=== GenHowTo Smoke Test ===" | tee "${LOG_FILE}"
echo "Log: ${LOG_FILE}"

# ── Check repo exists ─────────────────────────────────────────────────────────
if [ ! -d "${GENHOWTO_DIR}" ]; then
    echo "ERROR: ${GENHOWTO_DIR} not found. Run: bash scripts/setup.sh" | tee -a "${LOG_FILE}"
    exit 1
fi

SHA=$(git -C "${GENHOWTO_DIR}" rev-parse HEAD 2>/dev/null || echo "unknown")
echo "GenHowTo commit: ${SHA}" | tee -a "${LOG_FILE}"

# ── Run Python smoke snippet ──────────────────────────────────────────────────
python - <<PYEOF 2>&1 | tee -a "${LOG_FILE}"
import sys, os

GENHOWTO_DIR = "${GENHOWTO_DIR}"

# Make the repo importable
if GENHOWTO_DIR not in sys.path:
    sys.path.insert(0, GENHOWTO_DIR)

print(f"Python: {sys.version}")
print(f"GenHowTo path: {GENHOWTO_DIR}")

# Try to import top-level modules/packages present in the repo
import importlib, pathlib

root = pathlib.Path(GENHOWTO_DIR)

# Collect importable Python files / packages at the top level
candidates = []
for p in sorted(root.iterdir()):
    if p.suffix == ".py" and p.stem != "__init__":
        candidates.append(p.stem)
    elif (p / "__init__.py").exists():
        candidates.append(p.name)

print(f"Top-level importable candidates: {candidates}")

success = []
failure = []
for mod in candidates:
    try:
        importlib.import_module(mod)
        success.append(mod)
        print(f"  ✓ import {mod}")
    except Exception as e:
        failure.append(mod)
        print(f"  ✗ import {mod}  →  {type(e).__name__}: {e}")

print(f"\nSummary: {len(success)} imported, {len(failure)} failed")
if not candidates:
    print("WARNING: No importable modules found — check GENHOWTO_DIR path.")
PYEOF

echo ""
echo "✓ GenHowTo smoke test done. Log: ${LOG_FILE}"
