#!/bin/bash
# Makes "Unknown Kitty Files" in Applications, and has macOS start the studio at login and keep it running. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$PWD; id=com.unknownkittyfiles.studio
apps=/Applications; [ -w "$apps" ] || { apps="$HOME/Applications"; mkdir -p "$apps"; }
app="$apps/Unknown Kitty Files.app"
for a in /Applications "$HOME/Applications"; do [ ! -x "$a/Unknown Kitty Files.app/Contents/MacOS/Studio" ] || app="$a/Unknown Kitty Files.app"; done
q=${dir//\\/\\\\}; q=${q//\"/\\\"}
if [ ! -x "$app/Contents/MacOS/Studio" ]; then  # the real app (mac/) stays; without it, make a simple one that opens the page
rm -rf "$app"
osacompile -o "$app" -e "try" -e "do shell script \"/bin/bash \" & quoted form of \"$q/scripts/open.sh\"" -e "on error m number n" \
  -e "display dialog \"The studio could not start. Restart your Mac and try once more.\" buttons {\"OK\"} default button 1 with title \"Unknown Kitty Files\"" -e "end try"
if t=$(mktemp -d) && mkdir "$t/i.iconset"; then
  for s in 16 32 128 256 512; do
    sips -z $s $s assets/channel/logo.png --out "$t/i.iconset/icon_${s}x${s}.png" >/dev/null
    sips -z $((s * 2)) $((s * 2)) assets/channel/logo.png --out "$t/i.iconset/icon_${s}x${s}@2x.png" >/dev/null
  done
  iconutil -c icns "$t/i.iconset" -o "$app/Contents/Resources/applet.icns" && rm -f "$app/Contents/Resources/Assets.car" || true
  rm -rf "$t"
fi
codesign --force --deep -s - "$app" 2>/dev/null || true
touch "$app"
fi
x() { printf '%s' "$1" | sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g'; }
plist="$HOME/Library/LaunchAgents/$id.plist"
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>$id</string>
<key>ProgramArguments</key><array><string>/bin/bash</string><string>$(x "$dir")/scripts/run.sh</string></array>
<key>RunAtLoad</key><true/>
<key>KeepAlive</key><true/>
<key>ThrottleInterval</key><integer>10</integer>
<key>ProcessType</key><string>Interactive</string>
</dict></plist>
P
launchctl bootout "gui/$(id -u)/$id" 2>/dev/null || true
sleep 1
launchctl bootstrap "gui/$(id -u)" "$plist" || launchctl load -w "$plist" || true
echo "$app"
