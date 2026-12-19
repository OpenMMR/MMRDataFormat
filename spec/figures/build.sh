#!/usr/bin/env bash
# Redraws the figures of the specification: spec/figures/<name>.svg from <name>.py (needs uv, or set PYTHON to
# a Python with matplotlib).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
PYTHON=${PYTHON:-"uv run -q --no-project --with matplotlib python"}
for f in [a-z]*.py; do
  [ "$f" = sketch.py ] && continue
  $PYTHON "$f"
  echo "spec/figures/${f%.py}.svg"
done
