#!/bin/bash
# Puts a Mac to work: finds or installs the studio, updates it, picks the faster renderer, starts the approved videos.
# Safe to run again at any time. Your videos, settings and recordings (data, models, config.json) are never touched.

main() {
  set -euo pipefail
  export PATH="$HOME/.local/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
  say() { printf '\n\033[1m%s\033[0m\n' "$1"; }
  local dir="" f
  # the copy that is already installed wins; then any unzipped copy
  while IFS= read -r f; do
    [ -f "$(dirname "$f")/src/ufiles/cli.py" ] || continue
    [ -n "$dir" ] || dir=$(dirname "$f")
    if [ -d "$(dirname "$f")/.venv" ]; then dir=$(dirname "$f"); break; fi
  done < <(find "$HOME/UnknownKittyFiles" "$HOME/Documents" "$HOME/Desktop" "$HOME/Downloads" "$HOME/Movies" -maxdepth 4 -name "Start Studio.command" -not -path "*/.Trash/*" 2>/dev/null || true)
  [ -n "$dir" ] || dir="$HOME/UnknownKittyFiles"
  mkdir -p "$dir"
  cd "$dir"
  say "Studio folder: $dir"
  while pgrep -f "scripts/setup.sh" >/dev/null; do echo "Waiting for the first install to finish..."; sleep 20; done

  say "Updating the studio"
  curl -fsSL https://github.com/kennithdones8-glitch/youtube/archive/refs/heads/main.tar.gz | tar xz --strip-components 1
  chmod +x "Start Studio.command" scripts/*.sh
  SKIP_MODELS=1 bash scripts/setup.sh
  [ -f data/meow/milo.flac ] || echo "Note: your own meow is not in this folder, so a stand-in is used. Copy data/meow from the zip."

  say "Writing model (downloads in the background)"
  if ! command -v ollama >/dev/null && [ ! -d /Applications/Ollama.app ]; then
    echo "Not installed yet. Get the free app at https://ollama.com/download, open it, then paste the same line again."
    open https://ollama.com/download || true
  else
    open -a Ollama 2>/dev/null || true
    mkdir -p data
    (sleep 8; o=$(command -v ollama || echo /Applications/Ollama.app/Contents/Resources/ollama)
     for m in qwen2.5:7b-instruct qwen2.5:14b-instruct; do "$o" pull "$m"; done) > data/models.log 2>&1 &
  fi

  say "This Mac"
  sysctl -n machdep.cpu.brand_string 2>/dev/null || true
  system_profiler SPDisplaysDataType 2>/dev/null | grep "Chipset Model" || true
  if [ ! -f data/bench/cycles.png ]; then .venv/bin/ufiles bench --pick; else echo "Speed test already done: $(cat config.json 2>/dev/null || echo default)"; fi

  say "Starting the videos that you approved"
  for s in dancing_plague turritopsis; do
    .venv/bin/ufiles story "stories/$s.json" --go 2>&1 | tail -1 || true  # "already running" or "already made" is fine
  done
  .venv/bin/ufiles autopilot on
  say "Working. Keep the Mac plugged in and this window open; closing the lid stops it."
  if curl -fs -o /dev/null http://127.0.0.1:8765; then
    open http://127.0.0.1:8765
    exec caffeinate -is -w "$(lsof -tiTCP:8765 -sTCP:LISTEN | head -1)"
  fi
  (sleep 3; open http://127.0.0.1:8765) &
  exec caffeinate -is .venv/bin/ufiles dashboard
}

log="${TMPDIR:-/tmp}/kitty-setup.log"
main "$@" </dev/null 2>&1 | tee "$log"
code=${PIPESTATUS[0]}
[ "$code" = 0 ] || printf '\n\033[1mIt stopped before the end (code %s). Take a screenshot of this window.\033[0m\n' "$code"
