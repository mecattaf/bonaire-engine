#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Run in a disposable compute checkout through runtime-test and unshare -Urn.
set -euo pipefail
cc=${CC:?set CC to a GCC-compatible compiler}
common=(-std=c11 -O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2
        -Wall -Wextra -Wpedantic -Werror -I. -Icommon -Iengines/loyal common/hash.c engines/engram/groups.c
        engines/loyal/bank.c engines/loyal/readers.c engines/loyal/storage/storage.c
        engines/loyal/storage/records.c)
"$cc" "${common[@]}" engines/engram/lookup.c engines/engram/trial.c \
    -fPIC -shared -pthread -Wl,-z,defs -o engram.so
"$cc" "${common[@]}" engines/engram/lookup.c engines/engram/test_lookup.c \
    -pthread -Wl,-z,defs -o test-lookup
./test-lookup
"$cc" "${common[@]}" -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer \
    engines/engram/lookup.c engines/engram/test_lookup.c -pthread -Wl,-z,defs -o test-san
./test-san
if [[ -f widened/engines/engram/lookup.c ]]; then
    "$cc" "${common[@]}" -Iengines/engram widened/engines/engram/lookup.c \
        engines/engram/trial.c -fPIC -shared -pthread -Wl,-z,defs -o wide.so
fi
"$cc" "${common[@]}" engines/engram/lookup.c engines/engram/test_groups.c \
    -pthread -Wl,-z,defs -o test-groups
./test-groups
"$cc" "${common[@]}" -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer \
    engines/engram/lookup.c engines/engram/test_groups.c -pthread -Wl,-z,defs -o test-groups-san
./test-groups-san
