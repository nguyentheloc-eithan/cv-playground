#!/bin/bash
# Start Pond Guard: both engines and the backend. Ctrl+C stops everything this script started.
#   ./run.sh          use the camera in config.json
#   ./run.sh --demo   use a drawn demo video
#   ./run.sh report   print what was entered on "Teach the system" and the score, without starting anything
#   ./run.sh check    test config.json and the camera only
set -u
APP="$(cd "$(dirname "$0")" && pwd)"
CORES="$APP/../../cores"
cd "$APP"
[ -x .venv/bin/python ] || { echo "Not installed yet. Run ./setup.sh first."; exit 1; }
case "${1:-}" in check|report) exec .venv/bin/python -m pond_guard "$1";; esac

mkdir -p logs
DEVICE=cpu; [ "$(uname)" = "Darwin" ] && DEVICE=coreml
PIDS=()
stop() { trap - EXIT INT TERM; [ ${#PIDS[@]} -gt 0 ] && kill "${PIDS[@]}" 2>/dev/null; exit "${1:-0}"; }
trap 'stop $?' EXIT
trap 'stop 0' INT TERM

healthy() { curl -fs -m 2 "http://127.0.0.1:$1/healthz" >/dev/null 2>&1; }

# keep NAME PORT FOLDER COMMAND...: run an engine and start it again if it stops
keep() {
  local name=$1 port=$2 folder=$3; shift 3
  if healthy "$port"; then echo "$name: already running on port $port"; return; fi
  (
    child=
    trap 'kill $child 2>/dev/null; exit' TERM INT
    cd "$folder" || exit 1
    while true; do
      "$@" >>"$APP/logs/$name.log" 2>&1 &
      child=$!
      wait $child
      echo "$(date '+%F %T') $name stopped, starting it again" >>"$APP/logs/$name.log"
      sleep 3
    done
  ) &
  PIDS+=($!)
  for _ in $(seq 60); do healthy "$port" && { echo "$name: ready"; return; }; sleep 1; done
  echo "$name did not start. Last lines of logs/$name.log:"; tail -5 "logs/$name.log"; stop 1
}

keep pose 8500 "$CORES/pose-estimation" .venv/bin/python -m pose_ai.service
keep objects 8301 "$CORES/object-detection" ./build/release/uavsd_detection_service --config configs/engine_everyday.yaml --device "$DEVICE"
# A sleeping Mac watches nothing.
command -v caffeinate >/dev/null && { caffeinate -i -w $$ & PIDS+=($!); }

.venv/bin/python -m pond_guard "$@" &
BACKEND=$!
PIDS+=("$BACKEND")
wait "$BACKEND"
