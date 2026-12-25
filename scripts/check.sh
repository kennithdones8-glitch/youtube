#!/bin/bash
# Reports how far the studio got on this Mac and copies the report, so it can be pasted into the chat. Changes nothing.
main() {
  export PATH="$HOME/.local/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
  yes() { if eval "$2" >/dev/null 2>&1; then echo "yes  $1"; else echo "NO   $1"; fi; }
  echo "== Studio checkup =="
  echo "macOS $(sw_vers -productVersion 2>/dev/null), $(sysctl -n machdep.cpu.brand_string 2>/dev/null)"
  system_profiler SPDisplaysDataType 2>/dev/null | grep "Chipset Model" | sed 's/^ *//'
  echo "free disk: $(df -h "$HOME" | awk 'NR==2{print $4}')"
  found=0
  while IFS= read -r f; do
    d=$(dirname "$f"); [ -f "$d/src/ufiles/cli.py" ] || continue
    found=1; cd "$d" || continue
    echo; echo "folder: ${d/#$HOME/~}"
    yes "newest version" "grep -q cycles_gpu src/ufiles/cli.py"
    yes "studio installed" "[ -x .venv/bin/ufiles ]"
    yes "blender works" ".blender-env/bin/python -c 'import bpy'"
    yes "voice downloaded" "[ -s models/kokoro-v1.0.onnx ] && [ -s models/voices-v1.0.bin ]"
    yes "your meow" "[ -f data/meow/milo.flac ]"
    yes "speed test done" "[ -f data/bench/cycles.png ]"
    [ -f config.json ] && echo "settings: $(tr -d '\n' < config.json)"
    [ -x .venv/bin/ufiles ] && [ -f data/studio.db ] && .venv/bin/ufiles status 2>&1 | head -5
  done < <(find "$HOME/UnknownKittyFiles" "$HOME/Documents" "$HOME/Desktop" "$HOME/Downloads" "$HOME/Movies" -maxdepth 4 -name "Start Studio.command" 2>/dev/null)
  echo; [ $found = 1 ] || echo "NO   studio folder found"
  up=""; for p in 8765 8766 8767 8768 8769; do curl -fs -m 4 "http://127.0.0.1:$p/api/summary" 2>/dev/null | grep -q autopilot && { up=$p; break; }; done
  [ -n "$up" ] && { echo "yes  studio page is up on $up"; open "http://127.0.0.1:$up"; } || echo "NO   studio page is up"
  yes "still installing" "pgrep -f 'scripts/setup.sh|uv (sync|pip)|ollama pull'"
  yes "Ollama app" "[ -d /Applications/Ollama.app ] || command -v ollama"
  if [ -f "${TMPDIR:-/tmp}/kitty-setup.log" ]; then echo; echo "last lines of setup:"; tail -15 "${TMPDIR:-/tmp}/kitty-setup.log" | cut -c1-220; fi
}
main </dev/null | tee "${TMPDIR:-/tmp}/kitty-check.txt"
pbcopy < "${TMPDIR:-/tmp}/kitty-check.txt" 2>/dev/null && printf '\nCopied. Go to the chat and press Command + V.\n'
true
