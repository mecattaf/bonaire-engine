# Two positions on the Pups GPU path

**Start with two known prompt IDs.** Greedy decoding can use the second slot only if a draft is available. The first prediction must verify the draft before its state can become visible. Neither experiment changes the [LoyalAI v2 weights](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66). See the [physical PS4 comparison](PUPS-PAIR-RESULTS.md) and [Garlic transfer decisions](PUPS-GARLIC-TRANSFER.md).

## What the pair shares

The optional `BONAIRE_LOYAL_PAIR` target adds an eighth shader bundle. The [scheduler](../engines/loyal/bonaire/duo.c) joins two positions at the same projection, beyond the [single-position fusion](PUPS-GARLIC-KERNELS.md) of adjacent output matrices. A [wave of 64 lanes](../kernels/loyal-pair/pair.cl) decodes one 2,048-column row of unsigned bytes and its 16 FP16 scales once for both inputs. Each product uses the original BF16 weight reconstruction and FP32 accumulation order. Useful dot products rise from 1.97 to 3.94 FLOPs per packed weight byte. Activations, cache lines, outputs and expert loads cost extra.

| Two positions | Serial calls | Paired calls | Shared projections | Logical packed bytes reused |
|---|---:|---:|---:|---:|
| Neither needs logits | 2,678 | 2,537 | 141 | 1,078,272,000 |
| Both need logits | 2,690 | 2,548 | 142 | 1,594,777,600 |

The vocabulary head alone accounts for 516,505,600 bytes. The table counts a repeated weight plane once. Physical DRAM traffic depends on caching. Each position still chooses its own experts. All other calls retain causal ordering. Scratch, inputs and outputs are separate. State is shared. Use scalar steps at pair starts 2,050 (sparse selection changes) and 16,383 (last context slot).

## Keeping just the verified position

Garlic [suppresses state stores during verification](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/shaders/q27.cl#L505-L621). The optional `LOYAL_TENTATIVE` variant requires `LOYAL_PAIR` and adds a ninth bundle. Pups keeps FP32 recurrent state and its own convolution geometry. [Probe shaders](../kernels/loyal-tentative/tentative.cl) replace only the second position's 31 convolutions and 30 delta updates. They save the raw convolution inputs, delta QKV and parameters in **2,006,528 bytes** of extra work space. A full backup of just the mutable rings and delta matrices would take 66,158,592 bytes.

1. Process the known position normally. Retain its Engram history and all ten index frontiers. Retire both predictions and compare the first greedy ID with the proposed second input.
2. On mismatch, drop the journal and restore the first host frontier. KV beyond that position must remain invisible until overwritten. No recurrent restore or first-position replay is needed.
3. On agreement, [commit](../engines/loyal/bonaire/tentative.h) the 31 ring writes and 30 original delta updates from the journal. This separate stream has no host boundary. Finish and retire it before publishing the second position. Admit one pending journal at a time and invalidate the session on uncertain completion.

The [diagnostic ledger](../engines/loyal/bonaire/run.c) uses 1,958 GPU expert slots, 896 MiB in VRAM and an 8 MiB GTT allowance for auxiliary work on this console. Including page rounding, the 3,623,415,808-byte GTT cap leaves **100,548,608 bytes** for plain pairs, **98,541,568** with the journal and **33,968,128** with the full checkpoint. The tentative build with the optional prompt checkpoint has 31,961,088 bytes left. These are computed margins before runtime admission. The journal frees space in the GTT budget. It does not extend the 16,384-position context.

## Evidence and limits

* [Bindings](../engines/loyal/bonaire/test_pair_bindings.c), [schedule](../engines/loyal/bonaire/test_pair_schedule.c) and [journal](../engines/loyal/bonaire/test_tentative.c) tests passed with Jaguar-targeted Clang and separately with ASan and UBSan. They cover both head modes, the sparse seam, all nine dilated ring phases, all 61 commit destinations and injected failures. The gfx704 native and Linux VM bundles round-tripped through CLRX. Check all three manifests with [generate_manifest.py](../engines/loyal/bonaire/generate_manifest.py) using `--check`, `--pair --check` and `--tentative --check`.
* [Executor tests](../engines/loyal/bonaire/test_duo_executor.c) exercise real session transitions with mocked streams and host callbacks. A rejection commits one position. An acceptance commits two. A retained fence keeps the arena and both pending rows owned by the poisoned session. The two test variants also passed with sanitizers.
* On a Radeon 8060S, [isolated HIP tests](../engines/loyal/bonaire/test_pair_hip.py) used real weight planes, synthetic vectors and 512, 640, 1,024, 2,048, 4,096, 8,192, 10,240 and 248,320 output rows. All 1,650,432 FP32 results matched serial bytes. Two head medians summed to 4.520 ms versus 2.259 ms paired across five rounds of 48 launches each. These times describe one kernel.
* A [separate indexed HIP replay](../engines/loyal/bonaire/test_tentative_hip.py) ran the full 40-layer graph one position at a time on 13 fixed IDs, with 12 forced commits and six extra forced rejections. Digests matched serial execution for every retained hidden row, router, selected expert list, full logits and recurrent state. The Python test restored its own index and history. The separate PS4 trial used the compiled C executor and actual draft proposals.

## Interpreting the crossover

The PS4 comparisons include fresh calibration, separate expert miss counts and GPU timestamps. Garlic's [matrix timings](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/pc/tern_twins_ps4.txt#L47-L49) show why to tune per batch size. One variant cut its one-position total from 66.13 to 53.18 ms but raised the three-position total from 105.17 to 114.75 ms. Its [MSAD kernel](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/shaders/tern.h#L1087-L1103) assumes T13 weights and int8 activations, incompatible with these shared U8 projections.

For future [schema drafts](PUPS-VERIFY.md), apply Garlic's [adaptive choice](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/engine_spec27.inc#L453-L567) with newly measured costs. For acceptance probability `p`, use one draft only when `draft + probe + p × commit + (1 − p) × reject < (1 + p) × scalar`. Include host waits, cache pollution and failed proposals. Report verified IDs per wall second.

For repeated tool calls, [reuse the exact rendered token prefix](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/api_run.inc#L890-L941). Keep the last valid tip first, bind it to the full model and prompt configuration, and invalidate any frontier whose KV was overwritten. A longer-lived snapshot needs matching recurrent state, indices and Engram history too. [Measure save plus reload](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/api_run.inc#L655-L664) against prompt time saved before allocating disk space.

## Building and interpreting a trial

The paired binaries are opt-in. The static Nix target runs the existing Jaguar instruction audit on all three GPU executables. The CMake option is `-DBONAIRE_LOYAL_PAIR=ON`. The two experimental targets are `pups-gpu-pair` (checkpoint on a guess) and `pups-gpu-tentative` (journal on a guess). They leave the default single-position command available. No package includes model weights.

```sh
nix build .#static-pair
```

Use [the existing supervised admission procedure](PUPS-ADMISSION.md) and the [GPU trial gates](PUPS-GPU-TRIAL.md) before considering hardware. The preflight `plan` is for the single-position check. Each longer invocation makes a separate full placement decision. A plan alone grants no permission. Never use a failed diagnostic as a reason to raise the cap, renew a revoked lease or skip the single-position check. The runner takes the following arguments inside the approved harness.

```text
pups-gpu-tentative trial PREPARED KERNELS LEASE ONE.u32 1
pups-gpu-tentative MODE PREPARED KERNELS LEASE INPUT.u32 OUTPUTS 2048 write128 QUARTER_TABLE
```

* `batch` uses known prompt pairs and scalar feedback. This is the draft-free comparison.
* `lookup` uses the longest eligible 3–8 token suffix in committed history. It can propose one successor. `syntax` offers only format continuations in a recognized tool tag. Neither path invokes tools.
* `reject` is a negative control for the pinned coding prompt. Its first eligible guess is token zero. A valid rejection test requires an actual mismatch.
* `prefix` takes one in-process checkpoint before the last prompt token and replays the same suffix once. It requires the extra Garlic control bundle. It checks all first-position logits after restore, then all top-five IDs and score bits across the continuation. There is no cross-prompt state store.

The full invocation must fit the measured memory split. Preserve the runner's required input and checkpoint digests, model revision, boot identity and current sensor coverage. The grouped runner uses `write128` to avoid reading back write-combined GPU weights. Capacity is recalculated from available memory after the static upload. It still processes at most 64 output IDs per trial.

For offline review, build the matching `loyal_tentative_duo_profile_test` or `loyal_pair_duo_profile_test` with testing enabled. Generate the 171-position geometry from the pinned kernels. The geometry tests use a mock and provide no timing claim. The [paired verifier](../qualification/pups_check/paired.py) accepts the saved status, stdout and stderr plus the requested prompt and output counts. Use the independent, verified native 64-output control via `--coding64` for the long coding runs. The reviewer checks its numeric digest. Keep raw logs private. Check the boot, kernel log and thermal record independently.

```sh
loyal_tentative_duo_profile_test kernels --trace 171 > tentative.csv
python3 -IB qualification/pups_check/paired.py TRIAL --trace tentative.csv \
  --build tentative --mode prefix --prompt 54 --outputs 8
```

The cost model uses the larger of measured submit-to-retire wall time and GPU time, multiplied by three, plus a queue allowance. Only completed 100 ms sleeps requested by the submitting thread in the guard callbacks before queueing can be excluded from a calibration sample. The log shows these as `governor_sleep_ns`. Scheduling delay, interrupted sleeps, policy reads and fence waits remain charged. Measured execution and adaptive draft selection include cooling time. A pause can overlap service of a bank request, so adding the two counters can double-count elapsed time.
