#!/bin/bash
# Build ES-DE for the console as an ARM64 .deb, inside a container on the PC. Output: tools/out/
#   bash build/es-de/build.sh
# Needs podman and qemu-user binfmt support. Source and container storage stay in tools/, which git ignores.
set -euo pipefail
cd "$(dirname "$0")/../.."
TAG=v3.5.0
COMMIT=50e4b600ae533d772bae3ff880d11a09b05dbe84
SRC=tools/src/es-de
IMAGE=pistachio-es-de-build
JOBS=${JOBS:-12}
mkdir -p tools/src tools/out tools/podman/root tools/podman/run tools/build/es-de
pod() { podman --root "$PWD/tools/podman/root" --runroot "$PWD/tools/podman/run" "$@"; }

[ -d "$SRC" ] || git clone -q --depth 1 --branch "$TAG" https://gitlab.com/es-de/emulationstation-de.git "$SRC"
[ "$(git -C "$SRC" rev-parse HEAD)" = "$COMMIT" ] || { echo "error: unexpected ES-DE source" >&2; exit 1; }
pod image exists "$IMAGE" || pod build --platform linux/arm64 -t "$IMAGE" build/es-de

# No network while compiling. The updater is off: the console gets updates from this project.
pod run --rm --platform linux/arm64 --network=none \
    -v "$PWD/$SRC:/src" -v "$PWD/tools/build/es-de:/build" -v "$PWD/tools/out:/out" "$IMAGE" \
    bash -euc "cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release -DAPPLICATION_UPDATER=off
        cmake --build /build -j $JOBS
        cd /build && cpack -G DEB && cp -v ./*.deb /out/"
sha256sum tools/out/*.deb
