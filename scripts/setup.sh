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
say "1/4  Studio"
uv sync --python 3.12
say "2/4  Blender 4.5 LTS (about 350 MB)"
[ -x .blender-env/bin/python ] || uv venv --python 3.11 .blender-env
uv pip install -q --python .blender-env/bin/python "bpy>=4.5.10,<4.6" --extra-index-url https://download.blender.org/pypi/
say "3/4  Narration voice (about 350 MB)"
mkdir -p models
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s "models/$f" ] || { curl -fL --progress-bar "$base/$f" -o "models/$f.part" && mv "models/$f.part" "models/$f"; }
done
say "4/4  Writing model"
if command -v ollama >/dev/null; then
  ollama list 2>/dev/null | grep -q 'qwen2.5:7b-instruct' || ollama pull qwen2.5:7b-instruct || echo "Open the Ollama app, then run: ollama pull qwen2.5:7b-instruct"
else
  echo "Install the free Ollama app from https://ollama.com/download, open it, then run: ollama pull qwen2.5:7b-instruct"
fi
say "Checking"
uv run ufiles doctor || true
