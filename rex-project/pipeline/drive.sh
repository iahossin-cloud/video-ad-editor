#!/bin/bash
# drive.sh v1 v3 ... : idempotent full pipeline per video (base, mix, overlay, final)
cd "$(dirname "$0")"
OUT=/home/user/video-ad-editor/rex-project/out
for v in "$@"; do
  S=../remotion/src/specs/$v.json
  NAME=$(python3 -c "import json;print(json.load(open('$S'))['out_name'])")
  if [ -f "$OUT/$NAME" ]; then echo "skip $v"; continue; fi
  python3 rex.py $S base,mix || exit 1
  ../remotion/render_v.sh $(echo $v | tr a-z A-Z) 2>&1 | grep -v "^Rendered" || exit 1
  python3 rex.py $S final || exit 1
  echo "DONE $v"
done
