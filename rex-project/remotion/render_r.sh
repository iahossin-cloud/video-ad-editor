#!/bin/bash
# render_r.sh R1 -> transparent 1080x1920 PNG sequence (2160x3840 layout at scale 0.5)
set -e
ID=$1; L=$(echo $ID | tr A-Z a-z)
W=/tmp/claude-0/s/809004609554/scratchpad/rex2/work
cd "$(dirname "$0")"
rm -rf $W/$L/ov; mkdir -p $W/$L/ov
npx remotion bundle src/index.ts --out-dir=out/bundle_$L --log=error >/dev/null
npx remotion render out/bundle_$L $ID $W/$L/ov --sequence --image-format=png --scale=0.5 --concurrency=${CONC:-3} --log=error
echo "overlay done $ID $(ls $W/$L/ov | wc -l) frames"
