# A Qwen4 dsh adapter on frozen Pack of Pups

**All 40 attention projections accept the published adapter in a separate Strix lab binary.** Real factors changed both full-vocabulary logit hashes on one short coding example. The two winning IDs stayed the same. A zero-scale pass reproduced the ordinary lab hashes exactly. We have no evidence here of better answers, fewer tokens or a PS4 speedup.

## What was published

[Harness Hub's preview](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted-xhigh-preview/blob/b9620df2d09738fbf84b5a641cfa7086c59bf2d1/README.md) declares Apache 2.0 and names Qwen4-35B-A3B as its base. The [pinned file listing](https://huggingface.co/api/models/harness-hub/Qwen4-35B-A3B-dsh-adapted-xhigh-preview/revision/b9620df2d09738fbf84b5a641cfa7086c59bf2d1?blobs=true) includes an adapter, its [PEFT 0.22 config](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted-xhigh-preview/blob/b9620df2d09738fbf84b5a641cfa7086c59bf2d1/adapter_config.json), a card, banner and Git attributes. It supplies no base weights, tokenizer, launcher, training trajectories or standalone license file. Preserve attribution and check the scope of any future redistribution separately. This repository includes only our experiment, hashes and measurements.

The [offline audit](../references/loyal_memory/dsh_lora.py) checks the full adapter SHA-256, config digest, every tensor name, offset, shape, dtype and finite values. [Results](../qualification/evidence/2026-12-21/loyal/dsh/adapter.json) show 80 FP32 tensors, 6,881,280 scalars and **27,537,056 bytes** including an 11,936-byte header and length field. Rank 32 and alpha 64 give the additive correction `2 B(Ax)`. There is no dropout, bias, rank override or auxiliary saved module.

| Projection in each of layers 3, 7, …, 39 | Input → output | Scalars per layer | Pooled correction norm / Loyal norm |
|---|---:|---:|---:|
| Q | 2,048 → 8,192 | 327,680 | 0.1343% |
| K | 2,048 → 512 | 81,920 | 0.1268% |
| V | 2,048 → 512 | 81,920 | 0.0931% |
| O | 4,096 → 2,048 | 196,608 | 0.0863% |

For each group, sum the squared Frobenius norms over all ten layers before taking the square root of the ratio. The numerator uses `4 tr((A Aᵀ)(Bᵀ B))`. The denominator uses [Loyal's reconstructed matrix energies](../qualification/evidence/2026-12-21/loyal/pair/all.json). These are weight differences. Activation changes depend on the input. **49.67% of Q's squared correction norm lands on the sigmoid gate rows.** Each head has 256 query rows followed by 256 gate rows. Treating the 8,192 rows as just the first 4,096 query coordinates would misapply the adapter.

## What the publisher measured

The [training notes](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted-xhigh-preview/blob/b9620df2d09738fbf84b5a641cfa7086c59bf2d1/README.md#training) describe 130 steps of [TRL AsyncGRPO](https://huggingface.co/docs/trl/main/en/async_grpo_trainer), with vLLM rollouts on two B300s and updates on another two. Harbor tasks ran in sandboxes. A binary verifier determined success. Solved rollouts also received a tool-efficiency bonus and a length penalty capped at 0.2 by 65,536 generated tokens. The card leaves the task list, exact bonus weight and contamination checks unresolved. Only the ten full-attention layers received factors. The linear-attention blocks, routers, experts, n-gram lookup, [final mixer](PUPS-MIXER.md) and vocabulary head have none.

The [benchmark table](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted-xhigh-preview/blob/b9620df2d09738fbf84b5a641cfa7086c59bf2d1/README.md#results) reports three attempts per task. The advertised savings compare the median per-task token ratios on **jointly solved** tasks only.

| Benchmark | Valid paired tasks | Both solved | Mean output tokens on that subset | Median ratio | Mean solve rate over three attempts, base → adapted |
|---|---:|---:|---:|---:|---:|
| SWE-bench Pro hard subset | 50 | 42 | 65.3k → 42.0k | 0.59 | 76.7% → 76.0% |
| Terminal-Bench 2.1 | 87 | 68 | 51.3k → 30.0k | 0.56 | 74.3% → 67.8% |

The paired 95% intervals for the change in mean solve rate span −11.3 to +10.0 and −16.1 to +2.7 percentage points respectively. Both permit meaningful losses. Output includes thinking. The comparisons use internet-enabled sandboxes, a 262,144-token context, up to 65,536 output tokens per call and 100 steps per attempt. Total generated tokens can span many calls. None of those figures establishes how often a single 16K worker will finish.

## Harness and base identity

* The [profile and evaluation notes](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted-xhigh-preview/blob/b9620df2d09738fbf84b5a641cfa7086c59bf2d1/README.md#use-with-deepseek-harness-dsh) specify [dsh 0.2.2-rc.1](https://registry.npmjs.org/@deepseek-ai%2fdsh/0.2.2-rc.1), text chat via the OpenAI-compatible provider, developer role disabled, thinking enabled with effort `xhigh`, temperature 1.0, `qwen3_xml` tool parsing and `qwen3` reasoning parsing. Search and fetch tools were off. The example changes compaction headroom and the output allowance. The public source comments say evaluation used a launcher patch and Qwen's compatibility tokenizer. They flag unverified launcher, merge and architecture details. [Loyal's serving example](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/README.md) uses `qwen3_coder`. Compare parsed calls, schemas and result IDs before assuming parser interchangeability.
* The card identifies evaluation base [849378c8](https://huggingface.co/api/models/Qwen/Qwen4-35B-A3B/revision/849378c8db0d4537b7c6731738147378729d8920?blobs=true). The adapter config itself leaves the exact revision unset. Our [Qwen control](https://huggingface.co/api/models/Qwen/Qwen4-35B-A3B/revision/c93e56b88723044caa5fb44d752795e41f7a0cc8?blobs=true) has matching config, index, compatibility tokenizer and template Git blobs. Thirty of 33 shard digests match. The [intervening commits](https://huggingface.co/Qwen/Qwen4-35B-A3B/commits/c93e56b88723044caa5fb44d752795e41f7a0cc8) describe MTP updates. Shards 31–33 differ, and the [index](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/849378c8db0d4537b7c6731738147378729d8920/model.safetensors.index.json) places 1, 31 and 8 of the targeted matrices respectively in those files. Metadata alone cannot prove equality or differences for individual tensors.
* The [Loyal graph](PUPS-PAIR.md) has all 40 target names and dimensions but different weights. Four targeted O projections overlap [unusually changed outputs](PUPS-REVISION.md) at layers 23, 27, 31 and 35. The [tokenizer check](PUPS-TOKENIZER.md) found identical example IDs and distinct assistant-mask behavior. The native test below deliberately measures transfer to Loyal. No Qwen baseline with the adapter was run.

## Native transfer check

The [opt-in wrapper](../references/loyal_memory/dsh_lora.cpp) requires a mock lease, pinned config and file hashes, 2,618 slots and explicit `zero` or `real`. It reserves an extra 32 MiB for retained factors and scratch, discarding the temporary verification copy before model allocation. It rejects snapshot and restore options because a changed K or V invalidates prefix state. The [guarded projections](../engines/loyal/pups/graph.h#L164-L242) apply Q/K/V corrections before query and key normalization, rotation, gating and FP16 KV storage. O receives the gated attention output before residual injection. No correction targets the sparse selector directly. Later activations and routing can still change. All factors stay FP32, separate from the original codec. No model file was merged or rewritten.

* On two synthetic rows per projection the [zero control](../qualification/evidence/2026-12-21/loyal/dsh/zero.check.json) changed zero of 225,280 output values. The [real correction](../qualification/evidence/2026-12-21/loyal/dsh/real.check.json) differed from scalar FP64 accumulation by at most 8.27 × 10⁻⁹ in absolute terms, with relative L2 error 3.81 × 10⁻⁶. The two paths share the native offsets. The Python audit independently checks those offsets against the pinned header.
* For [54 public coding tokens](../qualification/evidence/2026-12-21/loyal/coding.json), [ordinary](../qualification/evidence/2026-12-21/loyal/dsh/stock.jsonl) and [zero](../qualification/evidence/2026-12-21/loyal/dsh/zero.jsonl) match on all 248,320 logits at the first prediction and one feedback step by SHA-256. With [real factors](../qualification/evidence/2026-12-21/loyal/dsh/real.jsonl), IDs 318 and 65 exchange second and third place at the first prediction. All arms pick 292 then 271. Real prefill needed four extra expert fills, 3,402,752 additional logical bytes. Timing and longer-run I/O differences need repeated measurements.
* The [static Jaguar instruction audit](../qualification/evidence/2026-12-21/loyal/dsh/binary.json) passed. The ordinary executable [compared byte for byte](../qualification/evidence/2026-12-21/loyal/dsh/checksums.txt) with its pre-probe build. The experiment ran only on Strix. No dsh instance, remote model code, credentials or live controls were involved.

## Reproduce offline

Use the [native build](../engines/loyal/pups/build.sh) object directory as `OBJ`, a private staged source tree as `SRC`, the verified Loyal cache containing `source` as `PUPS`, and the same musl Jaguar `CXX`. Start in a private Strix directory containing only the pinned adapter safetensors and config. Keep both files outside the checkout. The extra effort flag allows the separate lab's extended generation limit. This check uses two steps.

```sh
set -eu
runtime-test -- "$CXX" -O3 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2 \
  -fno-strict-aliasing -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror \
  -I. -I"$OBJ" -I"$SRC" -I"$SRC/common" -I"$SRC/engines/loyal" -I"$SRC/engines/loyal/pups" \
  -std=c++17 -static -s "$SRC"/references/loyal_memory/dsh_lora.cpp \
  "$OBJ"/governor.o "$OBJ"/hash.o "$OBJ"/bank.o "$OBJ"/readers.o "$OBJ"/index.o \
  "$OBJ"/storage.o "$OBJ"/records.o "$OBJ"/cold.o -pthread -lm \
  -DPUPS_LAB -DPUPS_DSH_LORA -DPUPS_EFFORT_PROBE "$OBJ"/test_inputs.o -Wl,--wrap=bnr_telemetry_read,--wrap=bnr_lease_read -o test-pups
runtime-test -- python3 "$SRC/references/loyal_memory/dsh_lora.py" "$PWD"
runtime-test -- env PUPS_DSH_FIXTURE="$PWD" PYTHONPATH="$SRC" \
  python3 -B -m unittest discover -s "$SRC/tests" -p test_loyal_dsh_lora.py -v
runtime-test -- python3 -c 'import json, struct, sys
x=json.load(open(sys.argv[1]))
with open("coding.u32","xb") as f:
    f.write(struct.pack("<54I",*x))' "$SRC/qualification/evidence/2026-12-21/loyal/coding.json"
runtime-test -- env PUPS_SLOTS=2618 PUPS_SCORES=1 "$OBJ/test-pups" \
  "$PUPS/source" "$PUPS" mock coding.u32 2 >stock.jsonl
for mode in zero real; do
    runtime-test -- env PUPS_SLOTS=2618 PUPS_SCORES=1 PUPS_DSH_DIR="$PWD" \
      PUPS_DSH_MODE="$mode" ./test-pups "$PUPS/source" "$PUPS" mock coding.u32 2 >"$mode.jsonl"
done
```

Record binary identity and mode alongside stdout. Separate trials should use matched budgets and independent prompt families. Compare unadapted effort settings first, then compare real and zero at fixed effort. Count validated tool calls, completed tests, output tokens including failed attempts, and expert bytes per solved task. Track premature stops and truncations explicitly. Exercise chunk splits and the [2,051 → 2,052 transition](PUPS-INDEX.md) with fresh caches. Use inert structured tool responses and deterministic verifiers. No harness process or external actions are necessary.
