#!/bin/bash
# Double-click to open The Unknown Files. Close this window to stop.
cd "$(dirname "$0")"; export PATH="$HOME/.local/bin:$PATH"
[ -x .venv/bin/ufiles ] && [ -x .blender-env/bin/python ] || bash scripts/setup.sh
(sleep 2; open "http://127.0.0.1:8765" 2>/dev/null || true) &
exec uv run --no-sync ufiles dashboard
