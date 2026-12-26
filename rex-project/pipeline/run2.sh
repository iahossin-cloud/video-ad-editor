#!/bin/bash
# run2.sh <step> r1 r2 ... : round-2 reels at 1080x1920 / 30 fps
cd "$(dirname "$0")"
export REX_FPS=30 REX_W=1080 REX_H=1920
export REX_SRC=/tmp/claude-0/s/809004609554/scratchpad/rex2/src
export REX_WORK=/tmp/claude-0/s/809004609554/scratchpad/rex2/work
export REX_OUT=/home/user/video-ad-editor/rex-project/out2
STEP=$1; shift
for v in "$@"; do python3 rex.py ../remotion/src/specs2/$v.json $STEP || exit 1; done
