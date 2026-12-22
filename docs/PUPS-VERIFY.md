# Verify small, predictable parts of a tool call

**Verify syntax with Pups itself. Leave decisions and values to the model.** The model accepted 545 of 548 proposed formatting and schema tokens. All 1,084 greedy predictions across the three panels had the same complete vocabulary score digests and accepted router rankings as serial generation. Matching serial generation also preserves its mistakes. No tool ran.

This is a CPU experiment with the unchanged [LoyalAI v2 checkpoint](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66), synthetic admission and local files on a shared Strix. Its hard limit is 16,384 rendered input plus requested output IDs, with a maximum of 64 predictions. The first prediction belongs to prompt processing. None of these binaries is an operator artifact.

## What the verifier does

The [proposal code](../engines/loyal/pups/propose.h) sees the completed output prefix. For instance, once the model has actually chosen `read` after the opening tag, the proposer can suggest the end of that line and start of the first required field. It supplies no filename, argument value, expected answer or permission. Offers are capped at eight tokens and truncated to leave space for the next verified prediction. The [tag token IDs](../engines/loyal/pups/verify_lab.py) are checked against the pinned tokenizer. A second proposer looks for the longest repeated suffix of length 3 to 16 in this request, breaking ties by recency. A prior answer from another request is never searched.

1. Save a [branch point](../engines/loyal/pups/branch_point.h) before attempting a nonempty proposal. The existing last verified token has yet to be processed as input.
2. Run that token plus the suggested continuation through the causal graph together. Read the full vocabulary at every position. Retain the same greedy tie rule.
3. Accept each match and the first differing model prediction. If the entire suggestion matches, also take the final prediction. Never publish an unverified token.
4. On a mismatch, reset the index count and incomplete group tail, recurrent state, convolutions and Engram history. Replay only the consumed inputs. The first different prediction awaits processing. Speculative KV rows beyond the cursor are inaccessible. Reads already issued, including speculative cache pollution, remain charged.

This follows the idea of [speculative decoding](https://arxiv.org/abs/2211.17192) with a deterministic verifier and compares a [prompt lookup](https://github.com/apoorvumang/prompt-lookup-decoding) baseline. The [implementation](../engines/loyal/pups/verify.cpp) uses neither trained draft weights nor stochastic acceptance. The result establishes no equivalence under sampling. Selection, argument checking and permission to execute are separate host decisions.

## The strongest counterexample to generic copying

| Panel | Jobs | Predictions | Serial passes | Tag passes | Tag matches / offered | Rejected tag blocks | Copy matches / offered | Rejected copy blocks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Thinking off](../qualification/evidence/2026-12-21/loyal/morning/off.json) | 12 | 302 | 290 | 116 | 174 / 174 | 0 | 81 / 295 | 35 |
| [Low effort](../qualification/evidence/2026-12-21/loyal/morning/low.json) | 12 | 494 | 482 | 278 | 204 / 205 | 1 | 110 / 445 | 54 |
| [Specialist](../qualification/evidence/2026-12-21/loyal/morning/specialist.json) | 16 | 288 | 272 | 105 | 167 / 169 | 2 | 70 / 278 | 32 |

The first two panels present the same 12 requests. There are 28 distinct jobs and 40 presentations. The third panel uses previously tested specialist examples. Treat all three as development evidence. A pass here is one outer verifier step, excluding rewind passes. The 1,044 serial input positions cost 1,053 executed positions with tags including discarded/replayed work. Generic copying cost 2,096 positions. This gap is why it is important to charge failed guesses.

| Panel | Serial / tags / copy generation time on Strix, seconds | Serial / tags / copy feedback expert fills |
|---|---|---|
| Off | 58.67 / 39.43 / 73.31 | 20,197 / 19,031 / 31,710 |
| Low | 99.27 / 75.02 / 131.51 | 33,069 / 31,760 / 51,026 |
| Specialist | 55.14 / 39.51 / 84.11 | 20,065 / 18,853 / 31,253 |

These are single observations per arm with uncontrolled competing load, trace collection and vocabulary hashing. Each panel starts a process, computes a 374-ID prefix, then runs the suffixes in fixture order with a shared 2,048-slot scoring cache. The table excludes load and prompt time, including the first prediction. Prefix and suffix bytes are separately recorded. Each expert fill requests 850,688 bytes from the storage interface. File-cache hits, physical HDD reads, network bytes and device latency require separate measurements.

[One standalone 443-ID prompt](../qualification/evidence/2026-12-21/loyal/morning/log.json) illustrates the risk. Tags took 19 passes versus 50, with all 31 offers accepted. Measured generation fell from 10.09 to 6.72 seconds while feedback fills **rose** from 3,324 to 3,388 under the single-job LRU policy. Prompt copying took 6,477 fills. A compute win on Strix could lose on slower storage.

## Checks and boundaries

The [16,320-position run](../qualification/evidence/2026-12-21/loyal/morning/verify-16320-4.json) reserved 64 reply IDs with 1,920 slots. The proposal matched twice, then failed. Replaying three positions recovered every one of the 654,800 accepted router rankings and all 51 complete output score hashes. The prompt deliberately repeats material. This checks execution near capacity, not the quality of long-range recall.

The same prompt also received a deliberately wrong first guess and a deliberate failure after two correct guesses. The verifier replayed one and three inputs respectively. The [4,096-position test](../qualification/evidence/2026-12-21/loyal/morning/verify-4096-4.json) repeats the partial failure past the sparse attention transition. The last prediction of a stopped sequence is never fed back. The checker restores layer-ordered ranks to token order, checks replayed ranks against the corresponding provisional rows and requires the complete accepted stream to match the serial reference. A rewind never refunds an I/O counter.

The allocation check charges 3,440 MiB including the full-length state and 432 MiB system allowance. Add 2 MiB per prefix chunk plus 4 MiB, the 84 MiB verifier allowance, 68 MiB for a shared branch point when present, and every cache record. This intentionally charges workspaces even where lifetimes differ. [Failure probes](../qualification/evidence/2026-12-21/loyal/morning/refusals.json) include malformed inputs, memory shortfall, held temperature, wrong prefix and withdrawal after speculative computation. Require a zero exit and a complete checked receipt. An interrupted run may have emitted a partial record.

## Reproduction on isolated compute

Use the [native build](PUPS-NATIVE.md) and [layer layout](PUPS-LAYER-PREFILL.md). Set `PUPS_BUILD_LAYER=1 PUPS_BUILD_EXPERIMENTS=1`. Keep `test-*` private. The working directory contains the pinned test binaries, with `../source`, the prepared cache under `..`, and `../stripe` for the log fixtures. Use a fresh destination. With the checkout on `PYTHONPATH` and pinned tokenizer and template dependencies, run the following in the isolated Strix runtime.

```sh
python3 -B -m engines.loyal.pups.negative_lab
for panel in off low specialist
do
  for mode in 0 1 2
  do
    taskset -c 0-7 python3 -B -m engines.loyal.pups.verify_lab "$panel" "$mode" "$panel-$mode"
  done
done
python3 -B - <<'PY'
from pathlib import Path
from engines.loyal.pups.verify_lab import SOURCES, combine
for name in SOURCES:
    combine(name,[Path(f'{name}-{m}') for m in range(3)],Path(name+'.json'))
PY
```

The mode order above reproduces the comparisons, without claiming repeatable wall times. The recorded trials interleaved panels. An early off/serial attempt ended with status 143. The complete same-input rerun supplied the serial result. A new measurement needs its own raw files. The repository contains compact receipts and hashes, with no generated reasoning, model files or executable actions.
