#!/bin/bash
# The studio's engine. macOS keeps it running (see app.sh); nobody needs to start it by hand.
# It puts a waiting update in place, opens the studio page's server, and goes back to the old version if the new one does not start.
REPO=${UFILES_REPO_URL:-https://github.com/kennithdones8-glitch/youtube}
U=data/update

ours() { curl -fs -m 4 "http://127.0.0.1:$1/api/summary" 2>/dev/null | grep -q '"autopilot"'; }

apply() {  # $1: the version to fetch
  local f
  rm -rf $U/new $U/old; mkdir -p $U/new $U/old
  curl -fsSL -m 900 "$REPO/archive/$1.tar.gz" -o $U/new.tar.gz || { echo "The update could not be downloaded; later"; return 0; }
  tar xzf $U/new.tar.gz -C $U/new --strip-components 1 || { echo "The download was damaged; later"; return 0; }
  rm -rf $U/new.tar.gz $U/new/data $U/new/models $U/new/config.json $U/new/.venv $U/new/.blender-env  # never the owner's things
  if [ ! -f $U/new/src/ufiles/cli.py ] || ! .venv/bin/python -m compileall -q $U/new/src >/dev/null; then echo "$1" >> $U/bad; return 0; fi
  for f in $U/new/* ; do [ -e "$(basename "$f")" ] && cp -R "$(basename "$f")" $U/old/; done
  cat data/version > $U/trial 2>/dev/null || echo unknown > $U/trial
  echo "$1" > data/version
  (cd $U/new && find . -type f ! -path './.*') > $U/files
  cp $U/new/scripts/run.sh scripts/run.part && mv scripts/run.part scripts/run.sh  # this very file is replaced whole, never half
  cp -R $U/new/. . && SKIP_MODELS=1 bash scripts/setup.sh || back
}

back() {  # the new version does not work here: put the old one back and do not try this one again
  local f
  echo "The new version did not start; going back"
  cat data/version >> $U/bad
  cp -R $U/old/. .
  while IFS= read -r f; do [ -e "$U/old/$f" ] || rm -f "$f"; done < $U/files  # files that only the new version had
  SKIP_MODELS=1 bash scripts/setup.sh || true
  cat $U/trial > data/version
  rm -f $U/trial
}

main() {
  cd "$(dirname "$0")/.." || exit 1
  export PATH="$HOME/.local/bin:/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
  mkdir -p $U
  local other pid port n=0
  other=$(cat data/run.pid 2>/dev/null)
  if [ -n "$other" ] && [ "$other" != $$ ] && ps -p "$other" -o command= 2>/dev/null | grep -q "run.sh"; then sleep 30; exit 0; fi  # already running
  echo $$ > data/run.pid
  touch $U/managed
  [ "$(cat data/studio.log 2>/dev/null | wc -c)" -lt 5000000 ] || mv data/studio.log data/studio.old.log
  exec >> data/studio.log 2>&1
  if [ -s $U/want ]; then other=$(cat $U/want); rm -f $U/want; echo "Updating to $other"; apply "$other"; fi
  port=$(.venv/bin/ufiles port) || port=8765
  .venv/bin/ufiles dashboard --port "$port" &
  pid=$!
  trap 'kill $pid 2>/dev/null; rm -f data/run.pid; exit 0' TERM INT
  until ours "$port"; do
    n=$((n + 1))
    if [ $n -gt "${UFILES_WAIT:-90}" ] || ! kill -0 $pid 2>/dev/null; then
      kill $pid 2>/dev/null; wait $pid 2>/dev/null
      [ -f $U/trial ] && back
      sleep "${UFILES_REST:-10}"
      exec /bin/bash scripts/run.sh
    fi
    sleep 1
  done
  echo "$port" > data/port
  rm -f $U/trial
  wait $pid
  sleep 1
  exec /bin/bash scripts/run.sh  # it closed for an update or stopped: start again, with the newest version of this file
}
main "$@"; exit
