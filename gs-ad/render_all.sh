cd /home/user/video-ad-editor/gs-ad; rm -f out/clean_*.mp4 out/cap_*.mp4
seq 0 61 854 | xargs -P4 -I{} sh -c 'b=$(( {}+61 )); [ $b -gt 854 ] && b=854; [ {} -lt $b ] && python3 render.py chunk {} $b'
for k in clean cap; do ls out/${k}_*.mp4 | sort | sed "s|out/|file '|;s|$|'|" > out/$k.txt; ffmpeg -v error -y -f concat -safe 0 -i out/$k.txt -c copy out/v_$k.mp4; done; echo DONE
