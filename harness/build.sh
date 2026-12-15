#!/bin/sh
# Build the e-Reader test harness against a local mGBA source tree that has been built as a
# static library (see harness/README.md):
#     MGBA=/path/to/mgba sh harness/build.sh
set -e
cd "$(dirname "$0")"
: "${MGBA:?set MGBA to your mGBA source directory}"
gcc -O2 -std=gnu11 $(cat defs.txt) -o harness harness.c \
    -I"$MGBA/include" -I"$MGBA/build/include" -I"$MGBA/src" "$MGBA/build/libmgba.a" \
    -lpng -lz -lm -lpthread -llzma -lfreetype
echo "built harness/harness"
