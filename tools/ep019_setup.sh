#!/usr/bin/env bash
# Obtain the production workline without checking out or running the game cache.
set -euo pipefail
cd "$(dirname "$0")/.."
rev=241729e49a11493f5d35e446d8b66fd94f51d77c
export T="$PWD/build/ep19"
export GODOT_SILENCE_ROOT_WARNING=1
archive="$PWD/build/recordings/ep19"
mkdir -p "$T"/{bin,home,logs} "$PWD/build/recordings"
if [[ ! -f build/godot-linux-x86_64 ]]; then
    curl --retry 3 -fsSL https://github.com/zhipijun1996/gunman-rush/releases/download/toolchain-godot-4.7.2-gunman-sd1/godot-4.7.2-gunman-sd1-linux-x86_64.zip -o "$T/engine.zip"
    echo "39f662a932eaacd949111659be3f2cc465edd4cd5822e8f632a724b605a8da2b  $T/engine.zip" | sha256sum -c -
    unzip -n "$T/engine.zip" godot-linux-x86_64 -d build
fi
echo 'eeaec2b65dc3234168be1e1cbcc89731514bbb78dfb2c1b502920c50830a0638  build/godot-linux-x86_64' | sha256sum -c -
[[ -e "$T/bin/godot" ]] || ln -s "$PWD/build/godot-linux-x86_64" "$T/bin/godot"
if [[ ! -e build/game ]]; then
    git init -q build/game
    git -C build/game remote add origin https://github.com/zhipijun1996/gunman-rush.git
fi
if ! git -C build/game cat-file -e "$rev^{commit}" 2>/dev/null; then
    git -C build/game fetch --depth=1 --no-tags --filter=blob:none origin "$rev"
fi
if [[ ! -d "$archive" ]]; then
    staging="$(mktemp -d build/recordings/ep19.XXXXXX)"
    git -C build/game archive "$rev" production tools/room_play tools/godot.sh docs/project/worklines/plains_dawn | tar -xf - -C "$staging"
    mv "$staging" "$archive"
fi
if [[ ! -e "$archive/production/.godot/global_script_class_cache.cfg" ]]; then
    HOME="$T/home" "$T/bin/godot" --headless --path "$archive/production" --import > "$T/import.log" 2>&1
    if grep -q 'ERROR:' "$T/import.log"; then echo "Check $T/import.log" >&2; exit 1; fi
fi
"$T/bin/godot" --version
