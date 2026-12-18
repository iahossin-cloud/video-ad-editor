#!/bin/bash
# render.sh V1 -> overlay ProRes 4444 into work dir
set -e
ID=$1; L=$(echo $ID | tr A-Z a-z)
W=${REX_WORK:-/tmp/claude-0/s/809004609554/scratchpad/work}
cd "$(dirname "$0")"
npx remotion bundle src/index.ts --out-dir=out/bundle --log=error >/dev/null
npx remotion render out/bundle $ID $W/$L/overlay.mov --codec=prores --prores-profile=4444 --pixel-format=yuva444p10le --image-format=png --concurrency=${CONC:-3} --log=error
echo "overlay done $ID"
