#!/usr/bin/env bash
# Run from video_rush. Use disposable snapshots only.
set -euo pipefail
export DISPLAY=${DISPLAY:-:176} LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=2
export GODOT="$PWD/build/godot-linux-x86_64"
echo "eeaec2b65dc3234168be1e1cbcc89731514bbb78dfb2c1b502920c50830a0638  $GODOT"|sha256sum -c -
export PATH="$PWD/.venv/bin:$PATH"
root=$PWD/build/recordings
case "$1" in
  pr)
    cd "$root/pr"
    mkdir -p tools
    printf 'exec "%s" "$@"\n' "$GODOT" > tools/godot.sh
    if [ ! -d build/space2/project ]; then bash experiments/space2/run.sh stage >stage.log 2>&1; fi
    bash experiments/art2/run.sh film
    python experiments/art2/encode.py
    bash experiments/art2/run.sh atlas
    ;;
  grey)
    cd "$root/pr"
    for take in forward rescue chase; do
      bash experiments/space2/run.sh film "$take"
    done
    ;;
  old)
    cd "$root/pr"
    "$GODOT" --headless --path production --import > old-import.log 2>&1
    bash art/rooms/plains_intro/v29/record_windward.sh P06 "$PWD/old"
    ;;
  art)
    cd "$root/pr"
    for id in a b c d; do bash experiments/art1/render.sh "$id" review; done
    ;;
  v)
    cd "$root/v"
    printf 'exec "%s" "$@"\n' "$GODOT" > tools/godot.sh
    "$GODOT" --headless --path production --import > import.log 2>&1
    python tools/v46_motion/review.py road --film
    ;;
  sunset)
    cd "$root/v"
    bash tools/v46_afterwind/build.sh "$PWD/sunset"
    mkdir -p sunset/high/home
    export WIND_TEST=high WIND_FILM=$PWD/sunset/high XDG_DATA_HOME=$PWD/sunset/high/home GUNMAN_DATA_HOME=$PWD/sunset/high/home
    "$GODOT" --path sunset/project --audio-driver Dummy --disable-vsync --fixed-fps 60 --quit-after 4450 >sunset/high/log 2>&1
    python tools/v46_afterwind/film.py sunset/high sunset/high.mp4 ||
      python "$root/../../tools/ep018_silent_take.py" sunset/high sunset/high.mp4
    ;;
esac
