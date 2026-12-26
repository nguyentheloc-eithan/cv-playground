#!/bin/bash
# Start Device Hub and what it needs. Ctrl+C stops everything this script started.
set -u
APP="$(cd "$(dirname "$0")" && pwd)"
CORE="$APP/../../cores/document-analysis"
cd "$APP"
[ -x .venv/bin/python ] && [ -x "$CORE/.venv/bin/python" ] || { echo "Not installed yet. Run ./setup.sh first."; exit 1; }
mkdir -p logs
PIDS=()
stop() { trap - EXIT INT TERM; [ ${#PIDS[@]} -gt 0 ] && kill "${PIDS[@]}" 2>/dev/null; exit "${1:-0}"; }
trap 'stop $?' EXIT
trap 'stop 0' INT TERM
up() { curl -fs -m 2 "http://127.0.0.1:$1" >/dev/null 2>&1; }
# start NAME PORT HEALTH FOLDER COMMAND...
start() {
  local name=$1 port=$2 path=$3 folder=$4; shift 4
  if up "$port$path"; then echo "$name: already running on port $port"; return; fi
  (cd "$folder" && exec "$@") >>"logs/$name.log" 2>&1 &
  PIDS+=($!)
  for _ in $(seq 60); do up "$port$path" && { echo "$name: ready"; return; }; sleep 1; done
  echo "$name did not start. Last lines of logs/$name.log:"; tail -5 "logs/$name.log"; stop 1
}
MODEL="$(ls "$CORE"/models/*.gguf 2>/dev/null | head -1)"
if [ -n "$MODEL" ] && [ -x "$CORE/models/llama/llama-server" ]; then
  start model 8401 /health "$CORE" models/llama/llama-server -m "$MODEL" --host 127.0.0.1 --port 8401 -c 8192 -np 1 -ngl 99
fi
start document-analysis 8400 /healthz "$CORE" .venv/bin/python -m doc_ai.service
.venv/bin/python -m device_hub &
BACKEND=$!
PIDS+=("$BACKEND")
wait "$BACKEND"
