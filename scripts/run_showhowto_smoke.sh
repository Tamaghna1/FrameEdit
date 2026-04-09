#!/usr/bin/env bash
# scripts/run_showhowto_smoke.sh
#
# Minimal smoke test for soCzech/ShowHowTo.
# Does NOT require any dataset; verifies that the repo can be imported and
# key modules are accessible.
#
# Prerequisites:
#   - bash scripts/setup.sh   (clones the repo into external/ShowHowTo)
#   - conda activate frameedit  (or another env with the required deps)
#
# Outputs are written to outputs/smoke/showhowto/
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SHOWHOWTO_DIR="${REPO_ROOT}/external/ShowHowTo"
LOG_DIR="${REPO_ROOT}/outputs/smoke/showhowto"
LOG_FILE="${LOG_DIR}/smoke_$(date -u '+%Y%m%dT%H%M%S').log"

mkdir -p "${LOG_DIR}"

echo "=== ShowHowTo Smoke Test ===" | tee "${LOG_FILE}"
echo "Log: ${LOG_FILE}"

# ── Check repo exists ─────────────────────────────────────────────────────────
if [ ! -d "${SHOWHOWTO_DIR}" ]; then
    echo "ERROR: ${SHOWHOWTO_DIR} not found. Run: bash scripts/setup.sh" | tee -a "${LOG_FILE}"
    exit 1
fi

SHA=$(git -C "${SHOWHOWTO_DIR}" rev-parse HEAD 2>/dev/null || echo "unknown")
echo "ShowHowTo commit: ${SHA}" | tee -a "${LOG_FILE}"

# ── Run Python smoke snippet ──────────────────────────────────────────────────
python - <<PYEOF 2>&1 | tee -a "${LOG_FILE}"
import sys, os

SHOWHOWTO_DIR = "${SHOWHOWTO_DIR}"

# Make the repo importable
if SHOWHOWTO_DIR not in sys.path:
    sys.path.insert(0, SHOWHOWTO_DIR)

print(f"Python: {sys.version}")
print(f"ShowHowTo path: {SHOWHOWTO_DIR}")

# Try to import top-level modules/packages present in the repo
import importlib, pathlib

root = pathlib.Path(SHOWHOWTO_DIR)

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
    print("WARNING: No importable modules found — check SHOWHOWTO_DIR path.")
PYEOF

echo ""
echo "✓ ShowHowTo smoke test done. Log: ${LOG_FILE}"
