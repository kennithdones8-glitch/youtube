#!/bin/bash
# Puts a Mac to work, once: finds or installs the studio, updates it, picks the faster renderer, and makes the app that runs by itself from then on.
# Safe to run again at any time. Your videos, settings and recordings (data, models, config.json) are never touched.

main() {
  set -euo pipefail
  export PATH="$HOME/.local/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
  say() { printf '\n\033[1m%s\033[0m\n' "$1"; }
  local dir="" f src=""
  # started from a zip that carries its own version: install these files instead of downloading
  f=${BASH_SOURCE[0]:-}
  if [ -n "$f" ] && [ -f "$(dirname "$f")/../zip-version" ]; then src=$(cd "$(dirname "$f")/.." && pwd -P); fi
  # the copy that is already installed wins; then any unzipped copy
  while IFS= read -r f; do
    [ -f "$(dirname "$f")/src/ufiles/cli.py" ] || continue
    [ -n "$dir" ] || dir=$(dirname "$f")
    if [ -d "$(dirname "$f")/.venv" ]; then dir=$(dirname "$f"); break; fi
  done < <(find "$HOME/UnknownKittyFiles" "$HOME/Documents" "$HOME/Desktop" "$HOME/Downloads" "$HOME/Movies" -maxdepth 4 -name "Start Studio.command" -not -path "*/.Trash/*" 2>/dev/null || true)
  if [ -n "$src" ] && { [ -z "$dir" ] || [ ! -d "$dir/.venv" ]; }; then
    if [ -f "$HOME/UnknownKittyFiles/Start Studio.command" ]; then dir="$HOME/UnknownKittyFiles"; else dir=$src; fi  # an install that stopped halfway carries on
  fi
  [ -n "$dir" ] || dir="$HOME/UnknownKittyFiles"
  mkdir -p "$dir"
  cd "$dir"; dir=$(pwd -P)
  say "Studio folder: $dir"
  while pgrep -f "scripts/setup.sh" >/dev/null; do echo "Waiting for the first install to finish..."; sleep 20; done

  # close every running copy first; finished frames are kept
  launchctl bootout "gui/$(id -u)/com.unknownkittyfiles.studio" 2>/dev/null || true
  pkill -f "scripts/run.sh" 2>/dev/null || true
  for f in dashboard; do pkill -f "ufiles $f" 2>/dev/null || true; done
  for f in write work; do pkill -f "ufiles.cli $f" 2>/dev/null || true; done
  sleep 2
  # macOS keeps background programs out of Documents, Desktop and Downloads, so the studio moves next to them
  local home="$HOME/UnknownKittyFiles"
  if [ "$dir" != "$home" ] && [ ! -e "$home" ]; then
    cd "$HOME"
    if mv "$dir" "$home"; then
      [ "$src" != "$dir" ] || src=$home
      ln -s "$home" "$dir" 2>/dev/null || true
      rm -rf "$home/.venv" "$home/.blender-env"  # both remember the old place; they are made again below
      dir="$home"
      echo "Moved to $home"
    fi
    cd "$dir"
  fi

  say "Updating the studio"
  local new
  if [ -n "$src" ]; then
    new=$(cat "$src/zip-version")
    [ "$src" = "$dir" ] || cp -R "$src/." .
    rm -f zip-version
  else
    new=$(curl -fsSL -H "Accept: application/vnd.github.sha" https://api.github.com/repos/kennithdones8-glitch/youtube/commits/main || echo main)
    curl -fsSL "https://github.com/kennithdones8-glitch/youtube/archive/$new.tar.gz" | tar xz --strip-components 1
  fi
  mkdir -p data; echo "$new" > data/version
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

  say "Writing program"
  if command -v ollama >/dev/null || [ -d /Applications/Ollama.app ] || [ -d "$HOME/Applications/Ollama.app" ]; then echo "Found"; else
    mkdir -p "$HOME/Applications" data
    if curl -fL --progress-bar https://ollama.com/download/Ollama-darwin.zip -o data/ollama.zip && ditto -xk data/ollama.zip "$HOME/Applications"; then echo "Installed (free, from ollama.com)"; else echo "Could not be downloaded. The studio page will show what to do."; fi
    rm -f data/ollama.zip
  fi

  say "This Mac"
  sysctl -n machdep.cpu.brand_string 2>/dev/null || true
  if [ ! -f data/bench/cycles.png ] || ! grep -q frame_step config.json 2>/dev/null; then .venv/bin/ufiles bench --pick; else echo "Speed test already done"; fi
  .venv/bin/ufiles autopilot on

  say "Making the app"
  bash scripts/app.sh
  [ -n "${UFILES_APP:-}" ] || bash scripts/open.sh
  say "Done. You can close this window for good."
  echo "From now on, open Unknown Kitty Files from your Applications folder. It starts with your Mac, works in the background and updates itself."
}

log="${TMPDIR:-/tmp}/kitty-setup.log"
main "$@" </dev/null 2>&1 | tee "$log"
code=${PIPESTATUS[0]}
[ "$code" = 0 ] || printf '\n\033[1mIt stopped before the end (code %s). Take a screenshot of this window.\033[0m\n' "$code"
exit "$code"
