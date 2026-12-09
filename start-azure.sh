#!/bin/sh
set -eu
cd /app/pokemon-service
uvicorn main:app --host 127.0.0.1 --port 8001 &
PID_POKEMON=$!
cd /app/game-service
POKEMON_SERVICE_URL=http://127.0.0.1:8001 uvicorn main:app --host 127.0.0.1 --port 8002 &
PID_GAME=$!
cd /app/gateway
POKEMON_SERVICE_URL=http://127.0.0.1:8001 GAME_SERVICE_URL=http://127.0.0.1:8002 uvicorn main:app --host 0.0.0.0 --port 8000 &
PID_GATEWAY=$!
trap 'kill "$PID_POKEMON" "$PID_GAME" "$PID_GATEWAY" 2>/dev/null || true' TERM INT EXIT
wait "$PID_GATEWAY"
