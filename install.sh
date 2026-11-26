#!/usr/bin/env bash
# Install LestGauge for the current user: dependencies, then the console script.
# Installs project-level dependencies only and exits - it never starts anything.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

# Stale pip/setuptools silently break PEP 660 editable installs; upgrade first.
"$PYTHON" -m pip install --upgrade pip setuptools wheel

# Test runner (the tool itself is standard library only).
"$PYTHON" -m pip install -r requirements.txt

# Console entry point: `lestgauge` on PATH, plus `python3 lestgauge.py`.
"$PYTHON" -m pip install -e .

# Fail loudly here rather than at first run if the tree is incomplete.
"$PYTHON" -c "import lestgauge; print('lestgauge', lestgauge.__version__, 'imports cleanly')"
"$PYTHON" lestgauge.py --version

cat <<'DONE'

Setup complete.
  Try it : lestgauge --help
           lestgauge hairspring --diameter 28 --coils 12
  Tests  : python3 -m pytest
  Demo   : bash demo.sh
DONE
