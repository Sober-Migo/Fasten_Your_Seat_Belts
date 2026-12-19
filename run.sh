#!/usr/bin/env bash
#
# Cross-platform launcher for the Fasten Your Seat Belts portfolio app.
#
#   ./run.sh            # create the venv if needed, then run app.py
#
# It prefers `uv` when available (fast, hash-checked, exact `uv.lock`). When
# uv is not installed it transparently falls back to plain Python + pip using
# the pinned requirements.txt, so the project runs the same way either tool
# is present (or, for pure pip users, neither: it will use whatever python3
# you have). Only the interpreter is required, never a specific manager.

set -euo pipefail

cd "$(dirname "$0")"

# --- 1. Locate a Python interpreter (3.10 - 3.12) ------------------------------
pick_python() {
  local cand
  for cand in python3.11 python3.12 python3.10 python3 python; do
    if command -v "$cand" >/dev/null 2>&1; then
      "$cand" -c 'import sys;sys.exit(0 if (3,10)<=sys.version_info<(3,13) else 1)' 2>/dev/null \
        && { echo "$cand"; return 0; }
    fi
  done
  return 1
}

# --- 2. Ensure a virtualenv exists at ./.venv ---------------------------------
ensure_venv() {
  if [ -f .venv/pyvenv.cfg ]; then
    echo "[run] Found existing .venv"
    return 0
  fi
  if command -v uv >/dev/null 2>&1; then
    echo "[run] Installing dependencies with uv (fast path)..."
    # --no-install-workspace is implicit (package=false). The web app never
    # imports torch, so the lean core deps are all it needs. To also get
    # the CUDA training stack: uv sync --frozen --extra gpu
    uv sync --frozen --quiet
    echo "[run] venv ready via uv."
  else
    echo "[run] uv not found; falling back to pip in a fresh venv..."
    local py
    py=$(pick_python) || { echo "ERROR: no Python 3.10-3.12 interpreter found." >&2; exit 1; }
    echo "[run] Using $py ($($py --version 2>&1))"
    "$py" -m venv .venv
    # shellcheck disable=SC1091
    if [ -f .venv/bin/activate ]; then
      # shellcheck source=/dev/null
      . .venv/bin/activate
    else
      # Windows (git-bash)
      # shellcheck source=/dev/null
      . .venv/Scripts/activate
    fi
    "$py" -m pip install --upgrade pip --quiet
    "$py" -m pip install -r requirements.txt
    echo "[run] venv ready via pip."
  fi
}

# --- 3. Ensure the SQLite product database is built ---------------------------
python_for_venv() {
  if [ -x .venv/bin/python ]; then echo ".venv/bin/python"
  elif [ -x .venv/Scripts/python.exe ]; then echo ".venv/Scripts/python.exe"
  else echo "python"; fi
}
PY=$(python_for_venv)
if [ ! -f 05_applied_systems/01_hermes_sql_assistant/database/online_retail.sqlite ]; then
  echo "[run] Building SQLite product database..."
  "$PY" 05_applied_systems/01_hermes_sql_assistant/database/setup_db.py
fi

# --- 4. Launch. Default port 7861 (local); 7860 in a Space (SPACE_ID set) -----
export PORT="${PORT:-7861}"
echo "[run] Starting app on http://localhost:${PORT}/"
exec "$PY" app.py
