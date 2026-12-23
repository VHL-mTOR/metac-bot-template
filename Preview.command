#!/bin/zsh
set -eu
cd -- "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
  echo "Install the project first with uv sync --locked --no-dev."
  exit 1
fi
exec .venv/bin/python preview.py
