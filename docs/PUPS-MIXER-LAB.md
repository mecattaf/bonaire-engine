# Isolated final-mixer controls on Strix

**The file-backed rank-eight path reproduced the earlier in-memory synthetic correction across the full vocabulary.** This [lab wrapper](../references/loyal_memory/mixer_lab.cpp) can retain one terminal feature for a supervised next-token example and apply a separate pair of low-rank updates in a later process. Nothing merges into Loyal. The controls below concern file handling, feature identity and arithmetic. Task performance requires its own evaluation.

## Matched public controls

All three processes used the [same 54 coding tokens](../qualification/evidence/2026-12-21/loyal/coding.json), one prediction, 2,618 slots, wrapped synthetic telemetry and an extra 8 MiB reserve. Each arm selected ID 292. The [full digests](../qualification/evidence/2026-12-21/loyal/mixer_lab/controls.json) compare against the [previous independent control](PUPS-MIXER.md).

| Mode | Intervention | SHA-256 comparison over 248,320 FP32 logits |
|---|---|---|
| [capture](../qualification/evidence/2026-12-21/loyal/mixer_lab/capture.jsonl) | Copy the last residual and run the unchanged mixer | Matches the ordinary baseline |
| [zero](../qualification/evidence/2026-12-21/loyal/mixer_lab/zero.jsonl) | Run both rank-eight products with all factors zero | Matches the ordinary baseline |
| [real with synthetic factors](../qualification/evidence/2026-12-21/loyal/mixer_lab/synthetic.jsonl) | Load the earlier deterministic factors from a separate raw file | Matches the earlier two-projection control |

The feature was exactly 32,768 bytes, mode 0600. Its digest matched the previous in-memory vector. A freshly built ordinary executable matched the prior default binary byte for byte. The [lab static instruction check](../qualification/evidence/2026-12-21/loyal/mixer_lab/mixer-isa.json) passed. This is a separate compute test. No console or live lease was used.

## Data contract

* Use `PUPS_MIXER_MODE=capture` with one prediction and a fresh `PUPS_FEATURE_PATH` under private scratch. [The existing hook](../engines/loyal/pups/trial.cpp) copies 4 × 2,048 FP32 values at the last input position, after layer 39 and before the final normalization. This position predicts the token **after** the supplied prefix. Pass the prefix up to the desired decision with its exact chat formatting. Exclude the target token. All four streams are contiguous in stream order.
* On success the probe creates the feature file exclusively, requires mode 0600, checks finite values and length, and synchronizes the file. Check exit status even when a score was printed. A failed write can leave a partial private file. Reject failed trials and never reuse their paths. Keep input identity, tokenizer, model, label and split alongside a private feature digest. Raw features are sensitive and stay outside Git.
* `PUPS_MIXER_MODE=zero` uses no files. For `real`, point `PUPS_MIXER_PATH` to an exact 540,672-byte regular file and provide its trusted lowercase SHA-256 via `PUPS_MIXER_SHA`. The loader checks the digest and rejects nonfinite entries. All arrays are little-endian FP32, row-major, with no header. The two evaluation modes never export features.
* The [two additions](../engines/loyal/pups/graph.h#L84-L104) apply only to the last mixer with scale one. For each projection compute `y = W x + B(Ax)`. The first update precedes division by four and SiLU. The second precedes sigmoid. Intermediate block mixers stay untouched. At a fixed prefix, a changed next-token choice can subsequently send generation down a different path.

| File order | Shape | Byte offset |
|---|---|---:|
| A down | 8 × 8,192 | 0 |
| B down | 256 × 8 | 262,144 |
| A up | 8 × 256 | 270,336 |
| B up | 8,192 × 8 | 278,528 |

## Reproduce the controls

Use a private working directory on Strix. Set `SRC` to the staged source, `OBJ` to the [musl Jaguar build outputs](../engines/loyal/pups/build.sh), `CXX` to the same musl compiler, and `PUPS` to the verified read-only model cache containing `source`. Start with a clean environment. This binary requires the exact slot setting, mock lease and one mode. Optional lab variables are `PUPS_SCORES`, `PUPS_LETTERS` and `PUPS_SEED`. Other `PUPS_*` settings, snapshots, layer loops, dsh and extra positional flags are excluded.

```sh
set -eu
umask 077
runtime-test -- "$CXX" -O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2 \
  -fno-strict-aliasing -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror \
  -I. -I"$OBJ" -I"$SRC" -I"$SRC/common" -I"$SRC/engines/loyal" -I"$SRC/engines/loyal/pups" \
  -std=c++17 -static -s "$SRC"/references/loyal_memory/mixer_lab.cpp \
  "$OBJ"/governor.o "$OBJ"/hash.o "$OBJ"/bank.o "$OBJ"/readers.o "$OBJ"/index.o \
  "$OBJ"/storage.o "$OBJ"/records.o "$OBJ"/cold.o -pthread -lm \
  -DPUPS_LAB -DPUPS_EFFORT_PROBE -DPUPS_MIXER_LAB "$OBJ"/test_inputs.o -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-pups
runtime-test -- env PUPS_MIXER_FIXTURE="$PWD" PYTHONPATH="$SRC" \
  python3 -B -m unittest discover -s "$SRC/tests" -p test_loyal_mixer_lab.py -v
runtime-test -- python3 -B -c 'import json, runpy, struct, sys
from pathlib import Path
src = Path(sys.argv[1])
ids = json.loads((src / "qualification/evidence/2026-12-21/loyal/coding.json").read_bytes())
with open("coding.u32", "xb") as f:
    f.write(struct.pack("<54I", *ids))
with open("control.f32", "xb") as f:
    f.write(runpy.run_path(str(src/"tests/test_loyal_mixer_lab.py"))["synthetic"]())' "$SRC"
export PUPS_SLOTS=2618 PUPS_SCORES=1
runtime-test -- env PUPS_MIXER_MODE=capture PUPS_FEATURE_PATH="$PWD/sample.f32" \
  ./test-pups "$PUPS/source" "$PUPS" mock coding.u32 1 >capture.jsonl
runtime-test -- env PUPS_MIXER_MODE=zero \
  ./test-pups "$PUPS/source" "$PUPS" mock coding.u32 1 >zero.jsonl
runtime-test -- env PUPS_MIXER_MODE=real PUPS_MIXER_PATH="$PWD/control.f32" \
  PUPS_MIXER_SHA=2141e2b31bfce5f107bd5a6b929057e4f89814d22a4330b339cd8ae3f0c15113 \
  ./test-pups "$PUPS/source" "$PUPS" mock coding.u32 1 >synthetic.jsonl
sha256sum sample.f32
grep scores_sha256 capture.jsonl zero.jsonl synthetic.jsonl
```

[Tests](../tests/test_loyal_mixer_lab.py) check stored hashes and exercise rejections with the isolated binary. They cover incorrect sizes, an invalid checksum, NaN and infinity, links, an existing feature, multiple capture steps, a simulated hot sensor and incompatible modes. The three positive native trials are separate from routine unit tests.
