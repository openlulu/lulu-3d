#!/bin/sh
set -eu
npm ci --no-audit --no-fund
npm test
tmp=$(mktemp -d)
trap 'rm -f "$tmp/lulu.glb"; rmdir "$tmp"' EXIT
cp site/assets/lulu.glb "$tmp/lulu.glb"
npm run build
npm test
npm run offline
cmp "$tmp/lulu.glb" site/assets/lulu.glb || { echo '模型已更新，请检查并提交重建结果'; exit 1; }
