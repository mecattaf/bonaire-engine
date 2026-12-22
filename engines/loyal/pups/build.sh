#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# From an empty compute-side build directory. Use a musl Jaguar toolchain.
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$dir/../../.." && pwd)
: "${CC:?musl gcc}" "${CXX:?musl g++}" "${OBJDUMP:?binutils objdump}"
python3 "$dir/layout.py" "${1:?verified Loyal v2 source directory}" >layout.inc
flags=(-O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2
       -fno-strict-aliasing -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror
       -I. -I"$src" -I"$src/common" -I"$src/engines/loyal")
objs=()
for item in governor/governor common/hash engines/loyal/{bank,readers,index,storage/storage,storage/records,cold/cold}; do
    obj="${item##*/}.o"
    "$CC" "${flags[@]}" -std=gnu11 -c "$src/$item.c" -o "$obj"
    objs+=("$obj")
done
link=("${flags[@]}" -std=c++17 -static -s "$dir/trial.cpp" "${objs[@]}" -pthread -lm)
"$CXX" "${link[@]}" -o pups-trial
python3 "$src/tools/check_jaguar.py" pups-trial --objdump "$OBJDUMP" --out pups-audit.json
sha256sum pups-trial
"$CC" "${flags[@]}" -std=gnu11 -c "$src/engines/loyal/jaguar/test_inputs.c" -o test_inputs.o
"$CXX" "${link[@]}" -DPUPS_LAB test_inputs.o -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-pups
./pups-trial missing missing missing missing 1 && exit 1 || test "$?" = 40
TEST_HOT=1 ./test-pups missing missing mock missing 1 && exit 1 || test "$?" = 40
"$CXX" "${flags[@]}" -std=c++17 -static "$dir/test_runtime.cpp" governor.o \
    -pthread -lm -Wl,--wrap=bnr_monotonic_ns -o test-runtime
./test-runtime
# Only the mock lab binary can evaluate multiple suffixes.
"$CXX" "${flags[@]}" -std=c++17 -static -s "$dir/branches.cpp" "${objs[@]}" \
    -pthread -lm -DPUPS_LAB test_inputs.o -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-branches
python3 "$src/tools/check_jaguar.py" test-branches --objdump "$OBJDUMP" --out branches-audit.json
sha256sum test-branches
"$CXX" "${flags[@]}" -std=c++17 -static -s "$dir/branches.cpp" "${objs[@]}" \
    -pthread -lm -DPUPS_LAB -DPUPS_PROFILE_LAB test_inputs.o \
    -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-profile
python3 "$src/tools/check_jaguar.py" test-profile --objdump "$OBJDUMP" --out profile-audit.json
sha256sum test-profile

if [[ ${PUPS_BUILD_LAYER:-0} == 1 ]]; then
    # One candidate object. Only the private test link includes fake inputs.
    "$CXX" "${flags[@]}" -std=c++17 -DPUPS_LAYER_CANDIDATE -c "$dir/trial.cpp" -o layer.o
    "$CXX" -static -s layer.o "${objs[@]}" -pthread -lm -o pups-layer-trial
    "$CC" "${flags[@]}" -std=gnu11 -DPUPS_TEST_LAYER_ONLY -c \
        "$src/engines/loyal/jaguar/test_inputs.c" -o layer-inputs.o
    "$CXX" -static -s layer.o "${objs[@]}" layer-inputs.o -pthread -lm \
        -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-layer-fixed
    "$CC" "${flags[@]}" -std=gnu11 -DPUPS_TEST_LAYER_ONLY -DPUPS_TEST_AVAILABLE -c \
        "$src/engines/loyal/jaguar/test_inputs.c" -o memory-inputs.o
    "$CXX" -static -s layer.o "${objs[@]}" memory-inputs.o -pthread -lm \
        -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-layer-memory
    "$CXX" "${link[@]}" -DPUPS_LAB -DPUPS_LAYER_LAB test_inputs.o \
        -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-layer
    "$CXX" "${flags[@]}" -std=c++17 -static -s "$dir/branches.cpp" "${objs[@]}" \
        -pthread -lm -DPUPS_LAB -DPUPS_LAYER_LAB test_inputs.o \
        -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-layer-branches
    for target in pups-layer-trial test-layer-fixed test-layer test-layer-branches; do
        python3 "$src/tools/check_jaguar.py" "$target" --objdump "$OBJDUMP" --out "$target-audit.json"
    done
    sha256sum layer.o pups-layer-trial test-layer-fixed test-layer test-layer-branches
    ./pups-layer-trial missing missing mock missing 1 && exit 1 || test "$?" = 40
    ./pups-layer-trial missing missing /mock/layer-fixture missing 1 && exit 1 || test "$?" = 40
    TEST_HOT=1 ./test-layer-fixed missing missing /mock/layer-fixture missing 1 && exit 1 || test "$?" = 40
    if [[ ${PUPS_BUILD_GROUP:-0} == 1 ]]; then
        "$CXX" "${link[@]}" -DPUPS_LAB -DPUPS_LAYER_LAB -DPUPS_GROUP_LAB test_inputs.o \
            -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-group
        python3 "$src/tools/check_jaguar.py" test-group --objdump "$OBJDUMP" --out test-group-audit.json
        sha256sum test-group
    fi
    if [[ ${PUPS_BUILD_RECYCLE:-0} == 1 ]]; then
        "$CXX" "${link[@]}" -DPUPS_LAB -DPUPS_LAYER_LAB -DPUPS_RECYCLE_LAB test_inputs.o \
            -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-recycle
        python3 "$src/tools/check_jaguar.py" test-recycle --objdump "$OBJDUMP" --out test-recycle-audit.json
        sha256sum test-recycle
    fi
    if [[ ${PUPS_BUILD_FIRST_TOUCH:-0} == 1 ]]; then
        "$CC" "${flags[@]}" -DPUPS_FIRST_TOUCH_TEST -std=gnu11 -c "$dir/test_first_touch.c" -o first-touch.o
        for arm in zero deferred; do
            opt=()
            if [[ $arm == deferred ]]; then opt=(-DPUPS_FIRST_TOUCH_LAB); fi
            "$CXX" "${link[@]}" -DPUPS_LAB -DPUPS_LAYER_LAB "${opt[@]}" first-touch.o \
                -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read,--wrap=pread -o "test-$arm"
            python3 "$src/tools/check_jaguar.py" "test-$arm" --objdump "$OBJDUMP" --out "$arm-audit.json"
            sha256sum "test-$arm"
        done
    fi
    if [[ ${PUPS_BUILD_ROWS:-0} == 1 ]]; then
        storage="$src/engines/loyal/storage"
        for bits in 11 13 15 16; do
            "$CC" "${flags[@]}" -std=gnu11 -static -s -DPUPS_ROW_CACHE_TEST \
                -DPUPS_ROW_CACHE_TEST_BITS="$bits" "$storage/test_row_capacity.c" \
                "$storage/storage.c" "$storage/records.c" "$src/common/hash.c" \
                "$src/engines/loyal/bank.c" "$src/engines/loyal/readers.c" \
                -pthread -lm -o "test-rows-$bits"
        done
        for unit in storage records; do
            "$CC" "${flags[@]}" -DPUPS_ROW_CACHE_TEST -DPUPS_ROW_CACHE_TEST_BITS=13 -std=gnu11 \
                -c "$storage/$unit.c" -o "wide-$unit.o"
        done
        # Isolated mock link. The comparison charges two expert slots per
        # request for the larger verified packet cache.
        "$CXX" "${flags[@]}" -std=c++17 -static -s "$dir/trial.cpp" \
            governor.o hash.o bank.o readers.o index.o wide-storage.o wide-records.o cold.o \
            -pthread -lm -DPUPS_LAB -DPUPS_LAYER_LAB test_inputs.o \
            -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-row-layer
        python3 "$src/tools/check_jaguar.py" test-row-layer --objdump "$OBJDUMP" --out row-audit.json
        sha256sum test-row-layer test-rows-*
    fi
fi
