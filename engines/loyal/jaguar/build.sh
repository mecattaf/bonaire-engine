#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Run in a new scratch directory on compute under runtime-test. Use the
# pinned patched llama.cpp sources and Jaguar static build in the arguments.
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$dir/../../.." && pwd)
cpp=$(realpath "${1:?patched llama.cpp root}")
build=$(realpath "${2:?Jaguar CMake build}")
: "${CC:?musl gcc}" "${CXX:?musl g++}" "${OBJDUMP:?binutils objdump}"
flags=(-march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2 -ffp-contract=off
       -I"$cpp/ggml/src" -I"$cpp/include" -I"$cpp/ggml/include" -I"$src")
libs=(-Wl,--start-group "$build/src/libllama.a" "$build"/ggml/src/libggml*.a -Wl,--end-group -pthread -lm)
for item in governor/governor common/hash engines/loyal/jaguar/tq1 engines/loyal/jaguar/test_dot; do
    "$CC" "${flags[@]}" -std=gnu11 -O3 -Wall -Werror -c "$src/$item.c" -o "${item##*/}.o"
done
"$CXX" "${flags[@]}" -static test_dot.o tq1.o "${libs[@]}" -o test-dot
./test-dot
"$CXX" "${flags[@]}" -std=c++17 -Wall -Werror -O2 -c "$dir/trial.cpp" -o trial.o
link=(-static -s trial.o governor.o hash.o tq1.o -Wl,--wrap=ggml_vec_dot_tq1_0_q8_K)
"$CXX" "${flags[@]}" "${link[@]}" "${libs[@]}" -o loyal-cpu-trial
python3 "$src/tools/check_jaguar.py" loyal-cpu-trial --objdump "$OBJDUMP" --out trial-audit.json
sha256sum loyal-cpu-trial
# Test-only inputs are absent from the trial binary. Never stage test-trial.
"$CC" "${flags[@]}" -std=gnu11 -O3 -Wall -Werror -c "$dir/test_inputs.c" -o test_inputs.o
"$CXX" "${flags[@]}" "${link[@]}" test_inputs.o -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read "${libs[@]}" -o test-trial
./loyal-cpu-trial missing missing square && exit 1 || test "$?" = 40
TEST_HOT=1 ./test-trial missing mock square && exit 1 || test "$?" = 40
