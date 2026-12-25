#!/bin/bash
# Shows the studio. Starts it first if it is not running. This is what the app in Applications does.
cd "$(dirname "$0")/.." || exit 1
ours() { p=$(cat data/port 2>/dev/null) && curl -fs -m 4 "http://127.0.0.1:$p/api/summary" 2>/dev/null | grep -q '"autopilot"'; }
up() { for _ in $(seq "$1"); do ours && return 0; sleep 1; done; return 1; }
if ! ours; then
  launchctl kickstart "gui/$(id -u)/com.unknownkittyfiles.studio" 2>/dev/null
  if ! up 45; then  # the background service cannot run here: start it from the app instead
    nohup /bin/bash scripts/run.sh </dev/null >/dev/null 2>&1 &
    up 90 || { echo "The studio could not start. Restart the Mac and try once more." >&2; exit 1; }
  fi
fi
url="http://127.0.0.1:$p"
[ -z "${UFILES_APP:-}" ] || { echo "$url"; exit 0; }  # the app shows it in its own window
[ ! -x "/Applications/Unknown Kitty Files.app/Contents/MacOS/Studio" ] || exec open -a "/Applications/Unknown Kitty Files.app"
for b in "Google Chrome" "Microsoft Edge" "Brave Browser"; do  # these can show it in a window of its own
  if [ -d "/Applications/$b.app" ]; then open -na "$b" --args --app="$url" --window-size=1440,940 && exit 0; fi
done
open "$url"
