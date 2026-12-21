#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# From an empty, isolated compute-side directory, outside the source tree.
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$dir/../../../.." && pwd)
: "${CC:?musl gcc}" "${CXX:?musl g++}" "${OBJDUMP:?binutils objdump}"
flags=(-O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2
       -fno-strict-aliasing -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror
       -I"$src/common" -I"$src/engines/loyal")
"$CC" "${flags[@]}" -std=gnu11 -c "$src/common/hash.c" -o hash.o
"$CC" "${flags[@]}" -std=gnu11 -c "$src/engines/loyal/bank.c" -o bank.o
"$CXX" "${flags[@]}" -std=c++17 -static "$dir/test.cpp" hash.o bank.o -o test-pups-simd
python3 "$src/tools/check_jaguar.py" test-pups-simd --objdump "$OBJDUMP" --out simd-audit.json
./test-pups-simd
