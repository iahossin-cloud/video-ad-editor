#!/bin/bash
# render_v.sh V1 -> transparent PNG sequence in work/<id>/ov (resumes from the first missing frame)
set -e
ID=$1; L=$(echo $ID | tr A-Z a-z)
W=${REX_WORK:-/tmp/claude-0/s/809004609554/scratchpad/work}
cd "$(dirname "$0")"
mkdir -p $W/$L/ov
npx remotion bundle src/index.ts --out-dir=out/bundle_$L --log=error >/dev/null
TOTAL=$(node -e "const s=require('./src/specs/$L.json');let t=0,o=0;for(const g of s.segments){t+=g.dur}console.log(Math.round(t*60))")
START=0
while [ -f $W/$L/ov/element-$(printf %04d $START).png ]; do START=$((START+1)); done
START=$((START>3?START-3:0))
if [ $START -lt $TOTAL ]; then
  npx remotion render out/bundle_$L $ID $W/$L/ov --sequence --image-format=png --frames=$START-$((TOTAL-1)) --concurrency=${CONC:-3} --log=error
fi
echo "overlay done $ID ($TOTAL frames)"
