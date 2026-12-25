#!/bin/bash
# Double-click to open the studio. The first time, this installs it; afterwards use the app in Applications.
cd "$(dirname "$0")" || exit 1
if [ ! -f zip-version ] && [ -f "$HOME/Library/LaunchAgents/com.unknownkittyfiles.studio.plist" ]; then exec bash scripts/open.sh; fi
exec bash scripts/mac.sh
