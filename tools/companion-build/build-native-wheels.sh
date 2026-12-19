#!/bin/sh
# Run in an isolated ARMv7 hard-float build environment, never on a printer.
set -eu
if [ "$#" -ne 2 ]; then
    echo "Usage: sh build-native-wheels.sh SOURCE_DIRECTORY NEW_OUTPUT_DIRECTORY" >&2
    exit 2
fi
sources=$1
output=$2
python3.11 -B -c 'import platform,sys; assert platform.machine() == "armv7l" and sys.version_info[:2] == (3,11)'
test ! -e "$output"
(
    cd "$sources"
    printf '%s  %s\n' \
      3828ee7586cd0b2091b6209e5ad53e20d0649bbe87164a459d0676e035e8f523 pillow-11.3.0.tar.gz \
      181d2b25de5a437b36aefedaf006ecb6fa3aa1328ec0236cdde15f32f9d3ff6d websockets-10.1.tar.gz |
      sha256sum -c -
)
sources=$(cd "$sources" && pwd)
mkdir -m 700 "$output"
output=$(cd "$output" && pwd)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
cp /usr/lib/arm-linux-gnueabihf/libjpeg.a /usr/lib/arm-linux-gnueabihf/libz.a "$scratch/"
export CC=gcc CXX=g++ LDSHARED="gcc -shared" LDFLAGS="-L$scratch"
python3.11 -B -m pip wheel --no-cache-dir --no-deps --no-build-isolation \
    --config-settings=jpeg=enable --config-settings=zlib=enable \
    --config-settings=tiff=disable --config-settings=jpeg2000=disable \
    --config-settings=freetype=disable --config-settings=lcms=disable \
    --config-settings=webp=disable --config-settings=xcb=disable \
    --wheel-dir "$output" "$sources/pillow-11.3.0.tar.gz"
python3.11 -B -m pip wheel --no-cache-dir --no-deps --no-build-isolation \
    --wheel-dir "$output" "$sources/websockets-10.1.tar.gz"
sha256sum "$output"/*.whl
