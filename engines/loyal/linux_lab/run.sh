#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# In an isolated Strix scratch copy, with PUPS pointing to the existing
# read-only inputs. Results in the new linux-results directory.
set -euo pipefail
umask 077
[[ $(uname -n) == strix-coordinator && $(pwd -P) == /tmp/* && -n ${PUPS:-} ]]
[[ $(stat -f -c %T "$PUPS/bank/experts.bin") == ext2/ext3 ]]
out=linux-results
mkdir "$out"
{
    uname -r
    grep '^Cpus_allowed_list:' /proc/self/status
    stat -f -c 'bank statfs type %T' "$PUPS/bank/experts.bin"
    python3 -V
    gcc --version | sed -n 1p
    x86_64-unknown-linux-musl-gcc --version | sed -n 1p
} >"$out/environment.txt"
sha256sum common/hash.{c,h} engines/loyal/{bank,readers}.{c,h} engines/loyal/{cache.h,plan.py} \
    engines/loyal/storage/{storage.c,storage.h,row_cache.h,native_aio.h} \
    engines/loyal/linux_lab/{reader.h,reader.c,test_reader.c,bench.c,replay.py,run.sh} \
    tools/check_jaguar.py tests/test_loyal_linux_lab.py >"$out/inputs.sha256"
python3 -B -m unittest discover -s tests -p test_loyal_linux_lab.py -v 2>&1 | tee "$out/tests.txt"
cc=x86_64-unknown-linux-musl-gcc
flags=(-std=gnu11 -Wall -Wextra -Werror -Icommon -Iengines/loyal -pthread)
target=(-static -O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2)
fixture=(engines/loyal/linux_lab/test_reader.c engines/loyal/readers.c common/hash.c)
gcc "${flags[@]}" -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all \
    -fno-omit-frame-pointer "${fixture[@]}" -o "$out/sanitized"
timeout 60 "$out/sanitized" >"$out/sanitized.json"
"$cc" "${flags[@]}" "${target[@]}" "${fixture[@]}" -o "$out/fixture"
timeout 60 "$out/fixture" >"$out/fixture.json"
cmp "$out/fixture.json" "$out/sanitized.json"
"$cc" "${flags[@]}" "${target[@]}" common/hash.c \
    engines/loyal/{readers,bank,storage/storage,linux_lab/reader,linux_lab/bench}.c -o "$out/bench"
python3 -B tools/check_jaguar.py "$out/fixture" "$out/bench" \
    --objdump x86_64-unknown-linux-musl-objdump --out "$out/audit.json"
python3 -B -m engines.loyal.linux_lab.replay "$PUPS" "$out/bench" "$out/replay.json"
sha256sum --check --quiet "$out/inputs.sha256"
