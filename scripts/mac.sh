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
  if [ ! -f data/meow/milo.flac ]; then  # bring the owner's meow over from the zip or an unzipped copy
    mkdir -p data/meow
    while IFS= read -r f; do
      case "$f" in
        *.zip) unzip -p "$f" "UnknownKittyFiles/data/meow/milo.flac" > data/meow/milo.part 2>/dev/null || true ;;
        *) cp "$f" data/meow/milo.part ;;
      esac
      if [ -s data/meow/milo.part ]; then mv data/meow/milo.part data/meow/milo.flac; echo "Your meow: found"; break; fi
    done < <(find "$HOME/Downloads" "$HOME/Desktop" "$HOME/Documents" -maxdepth 5 \( -name "UnknownKittyFiles*.zip" -o -path "*/data/meow/milo.flac" \) 2>/dev/null || true)
    rm -f data/meow/milo.part
  fi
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
  if [ ! -f data/bench/cycles.png ] || ! grep -q frame_step config.json 2>/dev/null; then .venv/bin/ufiles bench --pick; else echo "Speed test already done: $(cat config.json 2>/dev/null || echo default)"; fi

  say "Starting the videos that you approved"
  .venv/bin/ufiles story stories/deinocheirus.json --go --first 2>&1 | tail -1 || true
  for s in dancing_plague turritopsis hachiko ghost_army eels derinkuyu hessdalen ship_cat; do
    .venv/bin/ufiles story "stories/$s.json" --go 2>&1 | tail -1 || true  # "already running" or "already made" is fine
  done
  .venv/bin/ufiles autopilot on
  say "Opening the studio"
  local port=8765 n=0
  ours() { curl -fs -m 4 "http://127.0.0.1:$1/api/summary" 2>/dev/null | grep -q '"autopilot"'; }
  # an older copy may still be open, or another program may own the usual address
  pkill -f "ufiles dashboard" 2>/dev/null || true
  pkill -f "ufiles.cli write" 2>/dev/null || true
  pkill -f "ufiles.cli work" 2>/dev/null || true  # it starts again with the new settings and keeps finished work
  sleep 2
  while [ $port -lt 8775 ] && nc -z 127.0.0.1 $port >/dev/null 2>&1; do port=$((port + 1)); done
  .venv/bin/ufiles dashboard --port $port > data/dashboard.log 2>&1 &
  pid=$!
  trap '[ -z "${pid:-}" ] || kill $pid 2>/dev/null || true' EXIT
  until ours $port; do
    n=$((n + 1))
    if [ $n -gt 60 ] || ! kill -0 $pid 2>/dev/null; then echo "The studio page did not start:"; tail -15 data/dashboard.log; exit 1; fi
    sleep 1
  done
  open "http://127.0.0.1:$port" || true
  if [ -f data/bench/eevee.png ] && [ -f data/bench/cycles.png ] && [ ! -f data/bench/shown ]; then open data/bench/cycles.png data/bench/eevee.png && touch data/bench/shown; fi
  say "The studio is open: http://127.0.0.1:$port"
  echo "Keep the Mac plugged in, and the lid and this window open. Your videos are rendering now."
  caffeinate -is -w $pid
}

log="${TMPDIR:-/tmp}/kitty-setup.log"
main "$@" </dev/null 2>&1 | tee "$log"
code=${PIPESTATUS[0]}
[ "$code" = 0 ] || printf '\n\033[1mIt stopped before the end (code %s). Take a screenshot of this window.\033[0m\n' "$code"
