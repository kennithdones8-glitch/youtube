#!/bin/bash
# For the build machine only: opens the app from Downloads on a Mac that has never seen the studio, and checks what happens.
set -uo pipefail
S=$PWD/shots; mkdir -p "$S"; H="$HOME/UnknownKittyFiles"; bad=0
ok() { if eval "$2"; then echo "yes  $1"; else echo "NO   $1"; bad=1; fi; }
mkdir -p "$HOME/Downloads/new"; ditto -xk "build/Unknown Kitty Files.zip" "$HOME/Downloads/new"
rm -rf "/Applications/Unknown Kitty Files.app"
launchctl setenv STUDIO_SNAP "$S/window.png"
launchctl setenv STUDIO_JS "const o={title:document.title,h1:document.querySelector('h1')?.textContent,font:document.fonts.check('16px Host'),wide:document.documentElement.scrollWidth-innerWidth,secure:isSecureContext}; try{await navigator.clipboard.writeText('x');o.copy=1}catch(e){o.copy=String(e)} return JSON.stringify(o)"
# On a branch, the studio would "update" to the older main in the middle of the test: mark that version as one to skip.
main=$(git ls-remote origin refs/heads/main | cut -f1)
[ "$main" = "$(git rev-parse HEAD)" ] || (until [ -d "$H/data" ]; do sleep .2; done; mkdir -p "$H/data/update"; echo "$main" >> "$H/data/update/bad") &
open "$HOME/Downloads/new/Unknown Kitty Files.app"
for i in $(seq 150); do
  sleep 10
  [ $i != 3 ] || screencapture -x "$S/installing.png"
  [ ! -s "$S/window.png" ] || break
  [ $((i % 6)) != 0 ] || { echo "-- $((i / 6)) min"; tail -n 2 "${TMPDIR:-/tmp}/kitty-setup.log" 2>/dev/null | tr '\r' '\n' | tail -n 1 | cut -c1-160; }
done
screencapture -x "$S/screen.png"
cp "${TMPDIR:-/tmp}/kitty-setup.log" "$S/setup.log" 2>/dev/null; cp "$H/data/studio.log" "$S/studio.log" 2>/dev/null
ok "moved to Applications" '[ -x "/Applications/Unknown Kitty Files.app/Contents/MacOS/Studio" ]'
ok "icon on the desktop" '[ -s "$HOME/Desktop/Unknown Kitty Files" ]'
ok "studio installed" '[ -x "$H/.venv/bin/ufiles" ]'
ok "3D studio works" '"$H/.blender-env/bin/python" -c "import bpy"'
ok "window shows the studio" '[ -s "$S/window.png" ]'
cat "$S/window.png.txt"; echo
ok "still the version that was installed" '[ "$(cat "$H/data/version")" = "$(git rev-parse HEAD)" ]'
ok "background service runs" 'launchctl print "gui/$(id -u)/com.unknownkittyfiles.studio" | grep -q "state = running"'
port=$(cat "$H/data/port"); up() { curl -fs -m 4 "http://127.0.0.1:$port/api/alive" >/dev/null; }
osascript -e 'quit app "Unknown Kitty Files"'; sleep 4
ok "app closes" '! pgrep -f "Contents/MacOS/Studio" >/dev/null'
ok "studio goes on without the window" up
pkill -9 -f "ufiles.*dashboard"; for i in $(seq 40); do sleep 1; up && break; done
ok "comes back after a crash" up
for k in 1 2 3; do  # it once hung on two openings of three, so one is not enough
[ $k = 1 ] || { osascript -e 'quit app "Unknown Kitty Files"'; sleep 4; }
rm -f "$S/window.png"; open -a "Unknown Kitty Files"; for i in $(seq 90); do sleep 1; [ ! -s "$S/window.png" ] || break; done; echo "     $i seconds"
[ -s "$S/window.png" ] || { screencapture -x "$S/again.png"; cat "$S/window.png.log"; tail -n 20 "$H/data/studio.log"; pgrep -fl Studio; uptime
  for q in alive summary state; do curl -s -m 30 -o /dev/null -w "$q %{http_code} %{time_total} s\n" "http://127.0.0.1:$port/api/$q"; done
  sample "$(pgrep -f 'ufiles.*dashboard' | tail -n 1)" 3 2>/dev/null | head -n 60 | cut -c1-150; ps -Ao %cpu,etime,command -r | head -n 8 | cut -c1-150; }
ok "opens again, time $k" '[ -s "$S/window.png" ]'
done
ok "no Terminal was used" '! pgrep -x Terminal >/dev/null'
exit $bad
