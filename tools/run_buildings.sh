#!/usr/bin/env bash
# Usage: tools/run_buildings.sh S W N E id1,id2,...   (server must be running on :8000)
set -euo pipefail
S=$1; W=$2; N=$3; E=$4; IDS=$(echo "$5" | python3 -c 'import sys,json;print(json.dumps(sys.stdin.read().strip().split(",")))')
H='content-type: application/json'
API=http://localhost:8000
curl -fs -X POST $API/api/region/osm -H "$H" -d "{\"south\":$S,\"west\":$W,\"north\":$N,\"east\":$E}" >/dev/null
while [ "$(curl -s $API/api/state | python3 -c 'import json,sys;print(json.load(sys.stdin)["job"]["state"])')" = running ]; do sleep 2; done
PLAN=$(curl -fs -X POST $API/api/region/capture-plan -H "$H" -d "{\"views_per_building\":3,\"building_ids\":$IDS}" | python3 -c 'import json,sys;print(json.load(sys.stdin)["plan_path"])')
curl -fs -X POST $API/api/pipeline/proceed -H "$H" \
  -d "{\"stages\":[\"capture\",\"segment\",\"calibrate\",\"reconstruct\"],\"building_ids\":$IDS,\"capture_plan_path\":\"$PLAN\"}" >/dev/null
while :; do
  J=$(curl -s $API/api/state | python3 -c 'import json,sys;j=json.load(sys.stdin)["job"];print(j["state"],j["active_stage"],j["overall_percent"],j["message"])')
  echo "$J"
  case "$J" in completed*|error*|stopped*) break;; esac
  sleep 10
done
