#!/usr/bin/env bash
# Fresh read-only object store; never execute in the game checkout.
set -euo pipefail
pr=a429bcb0d7a31e732eb888b40a1231be0801e5e3
v=358d2877e7d40f4ec8c764b10a1aaebc4e0ffeda
main=1948a532fff94dddc092b031530e2f06b14c0833
mkdir -p build/recordings/{pr,v}
cd build
if [[ ! -e godot-linux-x86_64 ]]; then
  curl --retry 3 -fsSL https://github.com/zhipijun1996/gunman-rush/releases/download/toolchain-godot-4.7.2-gunman-sd1/godot-4.7.2-gunman-sd1-linux-x86_64.zip -o g.zip
  echo '39f662a932eaacd949111659be3f2cc465edd4cd5822e8f632a724b605a8da2b  g.zip'|sha256sum -c -
  unzip -o g.zip
fi
if [[ ! -d game/.git ]]; then
  git init -q game
  git -C game remote add origin https://github.com/zhipijun1996/gunman-rush.git
fi
for rev in 61e796acfcddeb0f3e9699369dd6ffd665aa2edc "$pr" "$v" "$main"; do
  git -C game cat-file -e "$rev^{commit}" 2>/dev/null || git -C game fetch -q --depth=1 origin "$rev"
done
git -C game diff --exit-code "$pr" "$main" -- production art/rooms/P06 art/rooms/plains_intro
git -C game archive "$pr" production experiments art/rooms/P06 art/rooms/plains_intro | tar xf - -C recordings/pr
git -C game archive "$v" production tools/v46_afterwind tools/v46_motion tools/v46_art | tar xf - -C recordings/v
