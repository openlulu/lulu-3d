set -eu
cd "$(dirname "$0")"
shasum -a 256 -c SHA256SUMS
node validate.mjs
node run.mjs
node offline-test.mjs
sh run compare.py
sh run contact.py
mkdir -p dist
build=$(mktemp -d dist/build.XXXXXX)
cp -R source rig.py run "$build"
(cd "$build" && sh run rig.py)
cmp Lulu44.glb "$build/Lulu44.glb"
echo "重建 GLB 逐字节一致"
