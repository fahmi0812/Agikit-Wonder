#!/usr/bin/env sh
set -e
if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "Error: python3 or python is required." >&2
  exit 1
fi
"$PY" "$(dirname "$0")/scripts/install.py" "$@"
