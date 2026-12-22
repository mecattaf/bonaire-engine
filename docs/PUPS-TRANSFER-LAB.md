# Testing dsh adaptation and recurrence on Pups v2

The first question is whether any change improves the number of verified jobs completed within one original PS4's memory and I/O budget. [Tunguz and the two model cards](PUPS-HARNESS-EVIDENCE.md) motivate three separate tests. Keep **unchanged Pups** as the control at each effort. Keep dsh on the host. A model's answer must pass an independent check before any action.

## What runs in the isolated lab

* [The dsh preview](PUPS-DSH-ADAPTER.md) adds two FP32 rank-32 factors to each of 40 Q, K, V or O projections. This is a Qwen4 adapter applied experimentally to Pups. The [native probe](../references/loyal_memory/dsh_lora.cpp) never merges it. It can affect the keys and values cached for identical input tokens.
* [Looped v2.2](PUPS-LOOPED.md) uses [a different bridge](PUPS-BRIDGE.md). The [C++ probe](../references/loyal_memory/loop.cpp) reuses the weights for layers 12 through 27 with a separate activation history at every depth. It re-enters layer 12 with the input retained on the first pass and the previous pass's final state, then injects that state immediately before layers 15, 19, 23 and 27. The token position advances once. Engram at layer 1 runs once. The DSH LoRA stays off.
* [Our mixer path](PUPS-MIXER-LAB.md) captures one last-position feature or applies separate rank-8 FP32 factors just before readout. [The training proposal](PUPS-HARNESS-TRAINING.md) separates verified decisions from answer length. This path does not alter a prior layer's history for fixed token IDs.
* The [split host design](PUPS-SPLIT-HOST.md) uses [the installed dsh contracts](PUPS-DSH-WIRE.md). The [local socket-pair test](../references/loyal_memory/window.py) uses a simulated request containing a canned search result. It starts no provider, accepts no network connections and performs no file tools. It counts every rendered token on the host, reserves the entire requested reply and checks the same limit on the worker. The preview permits up to 64 predictions. An internal trial may predict from the final context position, but host requests conservatively require **input + output ≤ 16,384** including the stop. Larger contexts advertised by the donors do not apply here.

## First recurrence measurements

On Strix, the [comparison](../qualification/evidence/2026-12-21/loyal/bridge/loop.json) measured a public 54-token coding prompt followed by one feedback position, at 2,150 expert slots for every run. T is the total number of passes over the core. All 15 native bridge operations on two synthetic positions matched the independent [FP64 reference](../references/loyal_memory/bridge.py) to within 3.28 × 10⁻⁷ absolute error. The first implementation omitted the eight-byte Safetensors length word when computing the payload offset. The independent comparison caught it. The corrected probe checks the exact file length, header offset and file digest. Only corrected results are included.

| Run | Depth | Prompt logical expert bytes | Through feedback | Peak RSS KiB |
|---|---:|---:|---:|---:|
| Unchanged | 40 | 2,483,158,272 | 2,501,022,720 | 4,593,888 |
| T = 1 | 40 | 2,483,158,272 | 2,501,022,720 | 4,593,976 |
| T = 2 | 56 | 2,752,826,368 | 2,769,840,128 | 4,809,764 |
| T = 3 | 72 | 3,008,883,456 | 3,024,195,840 | 4,974,628 |

Both T = 1 full-vocabulary digests matched stock. T = 2 and T = 3 changed both digests. All three produced the same top ID at each position. The logical Engram bytes were 1,867,776 for prefill and 1,933,312 through feedback in every case. The results describe one prompt and weight-transfer mechanics only. They provide no task-accuracy result and no physical disk throughput.

The native 16K buffers remain allocated. Each repeated core costs 161.13 MiB of history. T = 3 with the verified 48.875 MiB FP32 bridge costs about 371.14 MiB more before scratch. The loop executable charges **400 MiB extra** against synthetic admission at every T. This allows comparison at the same slot count. Plain effort and DSH use 2,618 slots in their own comparisons. Compare loop costs against its matched T = 1. Comparing the loop to a larger expert cache would mix two effects.

A useful first-order test counts block visits. Going from 40 to 72 visits requires reducing total evaluated positions by over 44.4% just to lower that count. For a common P-token input and G generated tokens, compare `72 × (P + G3 − 1)` with `40 × (P + G1 − 1)`. The final token need not be fed back. With 400 input tokens and 100 generated tokens at T = 1, even a one-token T = 3 answer already visits more blocks. This proxy ignores cache hits and different block costs. Measure bytes, elapsed time and correctness separately.

## Reproducible boundaries

The [rebuild hashes](../qualification/evidence/2026-12-21/loyal/bridge/binaries.txt) cover the default executable, unchanged stock lab, effort, LoRA, mixer and loop probes. All five lab builds passed the [static Jaguar instruction scan](../qualification/evidence/2026-12-21/loyal/bridge/audit.json). The default and stock lab builds remained byte-identical to their pre-probe equivalents. Only a separate build with both `PUPS_LAB` and `PUPS_EFFORT_PROBE` can request up to 1,024 predictions. A mock lease is mandatory. Prefix save/restore is disabled for these runs.

[The effort comparison](../references/loyal_memory/effort.py) uses the pinned tokenizer, chat template and four supported efforts. The task is one inert read or grep request or an explicit abstention, using shortened descriptions and the rc.5 argument types. It is not a full dsh session. A budget cutoff while thinking or answering counts as failure. We retain counts and score hashes, with no generated reasoning text or raw model activations in public receipts. Across the four efforts the role tokens and thinking delimiters differ, so a saved prefix cannot cross those differences.

Use a separate empty directory for each probe on Strix. Start with the [native musl build](../engines/loyal/pups/build.sh). Set SRC to the source root, OBJ to its verified build directory, CXX to the corresponding compiler, PUPS to the prepared cache root and BRIDGE to the verified [adapter directory](PUPS-BRIDGE.md). Use absolute paths. For the effort executable compile the same command with the ordinary trial source in place of loop.cpp, in its own directory. Set CONTROL to that resulting absolute test-pups path.

```sh
set -eu
runtime-test -- "$CXX" -O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2 \
  -fno-strict-aliasing -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror \
  -I"$OBJ" -I"$SRC" -I"$SRC/common" -I"$SRC/engines/loyal" -std=c++17 -static -s \
  "$SRC/references/loyal_memory/loop.cpp" "$OBJ"/governor.o "$OBJ"/hash.o "$OBJ"/bank.o \
  "$OBJ"/readers.o "$OBJ"/index.o "$OBJ"/storage.o "$OBJ"/records.o "$OBJ"/cold.o \
  -pthread -lm -DPUPS_LAB -DPUPS_EFFORT_PROBE "$OBJ/test_inputs.o" \
  -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-pups
for t in 1 2 3
do
  runtime-test -- env PUPS_PASSES="$t" PUPS_BRIDGE="$BRIDGE" PUPS_SLOTS=2150 PUPS_SCORES=1 \
    ./test-pups "$PUPS/source" "$PUPS" mock "$OBJ/coding.u32" 2 >"t$t.jsonl"
done
runtime-test -- env PUPS_SLOTS=2150 PUPS_SCORES=1 "$CONTROL" \
  "$PUPS/source" "$PUPS" mock "$OBJ/coding.u32" 2 >stock.jsonl
runtime-test -- env PYTHONPATH="$SRC" python3 -B -m references.loyal_memory.loop_verify \
  . "$BRIDGE" "$CONTROL" loop.json
```

The [verifier](../references/loyal_memory/loop_verify.py) requires NumPy and safetensors, the exact executable hashes and the pinned bridge. Prepare the public coding.u32 as in [the mixer check](PUPS-MIXER.md). Preserve independent launch and thermal checks for any future device testing. No probe is installed on the console.
