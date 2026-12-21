#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# From an empty compute-side build directory. No lab objects in the candidate.
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$dir/../../.." && pwd)
: "${CC:?musl gcc}" "${OBJDUMP:?binutils objdump}"
"$CC" -std=c11 -O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2 \
    -Wall -Wextra -Wpedantic -Werror -I"$src/common" -I"$src/governor" -I"$src/engines/loyal" \
    "$src/common/hash.c" "$src/governor/governor.c" "$src/engines/loyal/"{bank,readers}.c \
    "$dir/"{storage,nfs,trial}.c -static -s -pthread -lm -o loyal-storage-trial
python3 "$src/tools/check_jaguar.py" loyal-storage-trial --objdump "$OBJDUMP" --out storage-audit.json
sha256sum loyal-storage-trial
./loyal-storage-trial missing bank missing missing posix random 1 nfs-root && exit 1 || test "$?" = 40
