#!/bin/bash
# One-time setup. Installs everything inside this folder; free, no accounts. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")/.."
say() { printf '\n\033[1m%s\033[0m\n' "$1"; }
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null; then
  say "Installing uv (Python manager, from astral.sh)"
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
say "1/5  Studio"
uv sync --python 3.12
say "2/5  Blender 4.5 LTS (about 350 MB)"
[ -x .blender-env/bin/python ] || uv venv --python 3.11 .blender-env
uv pip install -q --python .blender-env/bin/python "bpy>=4.5.10,<4.6" --extra-index-url https://download.blender.org/pypi/
say "3/5  Narration voice (about 350 MB)"
mkdir -p models
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s "models/$f" ] || { curl -fL --progress-bar "$base/$f" -o "models/$f.part" && mv "models/$f.part" "models/$f"; }
done
say "4/5  Scanned rocks, trees and skies (about 440 MB, free, public domain)"
.venv/bin/python scripts/scans.py || echo "Not all of them arrived. They are tried again the next time this runs."
say "5/5  Writing model"
if [ -n "${SKIP_MODELS:-}" ]; then
  echo "Downloading in the background."
elif command -v ollama >/dev/null; then
  for m in qwen2.5:7b-instruct qwen2.5:14b-instruct; do  # 5 GB and 9 GB, downloaded once
    ollama list 2>/dev/null | grep -q "$m" || ollama pull "$m" || echo "Open the Ollama app, then run: ollama pull $m"
  done
else
  echo "Install the free Ollama app from https://ollama.com/download, open it, then run this again."
fi
[ -n "${SKIP_MODELS:-}" ] || { say "Checking"; uv run ufiles doctor || true; }
