# Can we reuse the frozen model's output to test a new mixer?

**Yes, on one public coding example.** The Strix lab saved the last position’s four FP32 streams in memory after block 39. Replaying only the final mixer and vocabulary projection with zero rank-eight adjustments reproduced every bit of all **248,320 logits**. The baseline matched the [ordinary lab binary](../qualification/evidence/2026-12-21/loyal/mixer/stock.jsonl) in a separate process. A second run reproduced the [probe receipt](../qualification/evidence/2026-12-21/loyal/mixer/check.json) byte for byte.

## What the controls establish

The [probe](../references/loyal_memory/mixer_probe.cpp) accepts only the digest of the public [54-token prompt](../qualification/evidence/2026-12-21/loyal/coding.json) serialized as little-endian uint32. The [capture point](../engines/loyal/pups/trial.cpp#L165-L176) copies 8,192 floats, or 32 KiB, before normalization. The copied state stays in this process. Storage for the experts and Engram closes before the replay. Only hashes and aggregate measurements leave the probe.

| Residual enabled | Logits with different FP32 bits | Largest absolute logit change |
|---|---:|---:|
| Neither, before controls | 0 | 0 |
| Down projection | 248,320 | 0.097669 |
| Up projection | 248,320 | 0.262109 |
| Both projections | 248,319 | 0.274593 |
| Neither, after controls | 0 | 0 |

The wrapper computes the mixer again using native normalization, nonlinearities and projection kernels. It adds `B(Ax)` before division and SiLU on the down projection and before sigmoid on the up projection. The synthetic factors use deterministic signs and diagonal leading blocks of size eight. Disabled factors keep A and zero B. The probe checks the captured vector digest on every pass and compares the FP32 patterns directly with the native output. The nonzero controls show that both insertion points affect the output. They cannot establish better answers or correct training gradients. No trained factors, raw features, weight edits, automatic loading or generation loop are involved.

The probe reserves 8 MiB beyond the ordinary allowance and uses 2,618 expert slots. The initial 2,701-slot setting failed the extra memory check. The ordinary comparison also used 2,618 slots. The mock hot condition exited 40, a non-mock invocation exited 2, and an incorrect 216-byte prompt exited 3. The [checksums](../qualification/evidence/2026-12-21/loyal/mixer/checksums.txt) include the original and freshly compiled default binaries. They compared byte for byte. The capture requires both lab and probe macros. No console or live lease was used.

## Reproduce on isolated Strix

Use a private staged source tree with the same musl Jaguar toolchain as [the native build](../engines/loyal/pups/build.sh). Set `SRC` to that tree, `OBJ` to its build products, `PUPS` to the verified read-only v2 cache containing `source`, and `CXX` to the musl C++ compiler. Run in an empty private scratch directory on compute. The pinned output hash intentionally fails closed if the native numerics change. Check the baseline independently before interpreting such a failure.

```sh
set -eu
runtime-test -- python3 -c 'import json, struct, sys
x=json.load(open(sys.argv[1]))
with open("coding.u32","xb") as f:
    f.write(struct.pack("<54I",*x))' "$SRC/qualification/evidence/2026-12-21/loyal/coding.json"
runtime-test -- "$CXX" -O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2 \
  -fno-strict-aliasing -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror \
  -I. -I"$OBJ" -I"$SRC" -I"$SRC/common" -I"$SRC/engines/loyal" -I"$SRC/engines/loyal/pups" \
  -std=c++17 -static -s "$SRC"/references/loyal_memory/mixer_probe.cpp \
  "$OBJ"/governor.o "$OBJ"/hash.o "$OBJ"/bank.o "$OBJ"/readers.o "$OBJ"/index.o \
  "$OBJ"/storage.o "$OBJ"/records.o "$OBJ"/cold.o -pthread -lm \
  -DPUPS_LAB "$OBJ"/test_inputs.o -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-mixer
runtime-test -- env PUPS_SLOTS=2618 PUPS_SCORES=1 "$OBJ/test-pups" \
  "$PUPS/source" "$PUPS" mock coding.u32 1 >stock.jsonl
runtime-test -- ./test-mixer "$PUPS/source" "$PUPS" mock coding.u32 >check.json
cmp check.json "$SRC/qualification/evidence/2026-12-21/loyal/mixer/check.json"
```

This tests a single terminal feature with shared numerical kernels. [Actual training](PUPS-ADAPTERS.md) would still need correctly aligned per-position features, a differentiable readout with verified gradients, held-out tasks and free-running comparisons.
