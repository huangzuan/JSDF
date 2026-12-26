#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .deps
temp=$(mktemp .deps/mtr.XXXXXX)
trap 'rm -f "$temp"' EXIT HUP INT TERM
curl --fail --location --retry 3 \
  'https://cdn.modrinth.com/data/XKPAmI6u/versions/Xurz5xWy/MTR-fabric-4.0.5%2B1.20.4.jar' \
  --output "$temp"
expected=a88a39094d5a95f426bd555818ae6d21f669da2f83a95d30b272c61449f90a0da730b39dd83547feac2fe280cdc3afbd85381d394e0ff394e5a1456dba2a16be
printf '%s  %s\n' "$expected" "$temp" | shasum -a 512 -c
mv "$temp" .deps/mtr.jar
