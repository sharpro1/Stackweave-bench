#!/bin/sh
set -eu
cd "$(dirname "$0")"
. ./vscode-package.sh
if [ ! -f code.deb ]; then
    printf '[ERROR] Fetch and verify code.deb before building\n' >&2
    exit 1
fi
actual=$(sha256sum code.deb | cut -d ' ' -f 1)
if [ "$actual" != "$expected" ]; then
    printf '[ERROR] code.deb is not the verified VS Code %s package; move it and fetch again\n' "$arch" >&2
    exit 1
fi
prefix=${IMAGE_PREFIX:-cua-handoff}
network=${BUILD_NETWORK:-default}
platform=linux/$arch
docker build --platform "$platform" --network "$network" -f Dockerfile -t "$prefix:base" .
docker build --platform "$platform" --network "$network" -f Dockerfile.browser --build-arg BASE_IMAGE="$prefix:base" -t "$prefix:browser" .
docker build --platform "$platform" --network "$network" -f Dockerfile.gnome --build-arg BASE_IMAGE="$prefix:browser" -t "$prefix:gnome" .
docker build --platform "$platform" --network "$network" -f Dockerfile.coding --build-arg BASE_IMAGE="$prefix:gnome" -t "$prefix:coding" .
docker build --platform "$platform" --network "$network" -f Dockerfile.agent --build-arg BASE_IMAGE="$prefix:coding" -t "$prefix:agent" .
printf '[COMPLETED] Built %s:agent for %s\n' "$prefix" "$platform"
