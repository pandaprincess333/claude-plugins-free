#!/bin/bash
# Packages every plugin in plugins/ into dist/<name>-<version>.plugin
set -e
cd "$(dirname "$0")/.."
mkdir -p dist
for d in plugins/*/; do
  n=$(basename "$d")
  v=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['version'])" "$d/.claude-plugin/plugin.json")
  out="dist/$n-$v.plugin"
  rm -f "$out"
  (cd "$d" && zip -qr "../../$out" . -x "*.DS_Store")
  echo "built $out"
done
