#!/bin/sh
# Anlab: starts the local web app (if not already running) and opens it in the browser.
# Usage from the Anlab folder: sh scripts/anlab.sh [stop]
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/tools/labor-venv/bin/python"
PORT=8747
URL="http://127.0.0.1:$PORT/"
LOG="$HOME/Library/Logs/Anlab.log"

running() { curl -s "$URL" 2>/dev/null | grep -q "<title>Anlab</title>"; }

if [ "$1" = "stop" ]; then
    PID=$(lsof -ti tcp:$PORT -sTCP:LISTEN)
    if [ -n "$PID" ] && running; then kill $PID && echo "Anlab stopped."; else echo "Anlab was not running."; fi
    exit 0
fi
if [ ! -x "$PY" ]; then
    echo "Anlab is not set up yet. Run: sh scripts/setup.sh"
    exit 1
fi
if ! running; then
    if lsof -ti tcp:$PORT -sTCP:LISTEN >/dev/null; then
        echo "Port $PORT is used by another program. Quit it and try again."
        exit 1
    fi
    mkdir -p "$(dirname "$LOG")"
    # Fully detached (all input/output redirected), so a launcher does not wait for it.
    (cd "$ROOT/labor" && FILMLABOR_PORT=$PORT exec nohup "$PY" -m filmlabor.server --no-browser) >>"$LOG" 2>&1 </dev/null &
    i=0
    while ! running && [ $i -lt 60 ]; do sleep 0.25; i=$((i+1)); done
    if ! running; then
        echo "Anlab did not start. Details: $LOG"
        exit 1
    fi
fi
open "$URL"
