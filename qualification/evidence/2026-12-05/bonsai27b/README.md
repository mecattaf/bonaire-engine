# Bonsai 2.5 / Qwen3.8-derived 27B overnight CPU slice

Both **published PTQ1_0 and PQ2_0 variants pass** the frozen full-vocabulary
I/O protocol on Strix. Each has 14 positive cases (eight actual embedding rows,
three final norm/transform inputs and three complete 248320-row heads), plus
four rejected negative controls. Worst head NMSE is 8.879926011394808e-14
against the frozen 1e-7 limit. Complete head weight decoding has zero bit
mismatches against pinned Prism C. Greedy and top-10 IDs match for all three
external-input head fixtures. Prepared final-norm bytes and ordered F32 inverse
transform bits match their source references exactly.

The negative controls detect a wrong H512 transform, changed head scale,
wrong token row and an invalid tied-head alias. The full source GGUF SHA256
and reversible prepared source identity are verified independently for each
variant. No model weights or C oracle binaries are stored in Git.

- `ptq-final/` and `pq2-final/` retain the actual source/header-bound graph
  bindings, capacity arithmetic, numerical cases, input/tool identities and
  source/compiler/binary-bound oracle receipts.
- `unit-tests.log` records ten host tests, including wrong 9B dimensions,
  omitted/duplicate/extra tensors, codec changes, source identity changes,
  context reduction, reduced reserves, incomplete/NaN I/O and basis isolation.
- `oracle-build.json` records the independent C oracle build. The PQ2 function
  is byte-identical to the pinned source body, with its published 34-byte ABI.

This is **CPU I/O evidence, not 64-layer inference, GPU execution, throughput,
MTP or PS4 qualification**. The bindings describe the exact 64-layer 27B model;
they do not emit its whole graph. Existing complete-model readiness gates stay
false. Source and protocol live under `engines/bonsai27b/`.

## Capacity result

The preserved 16K layout uses 1,073,741,824 FP16 KV bytes, 150,994,944 FP32
DeltaNet-state bytes and 5,898,240 FP32 convolution-state bytes. Fourteen full
attention-layer KV allocations use 896 MiB of carveout VRAM, retaining the
64 MiB VRAM reserve. The arithmetic also preserves 432 MiB OS, 60 MiB
workspace, 8 MiB runtime auxiliary, 64 MiB host staging and 32 MiB host
metadata/control reserves.

| Plan | PTQ1_0 | PQ2_0 |
| --- | ---: | ---: |
| Full GPU-resident GTT required | 6,345,134,080 | 7,604,654,080 |
| Observed usable GTT | 3,623,415,808 | 3,623,415,808 |
| Fits observed GPU map | false | false |
| Fits hypothetical 6 GiB usable GTT and physical budget | true, arithmetic only | false |
| Physical margin of that resident layout | 362,196,992 | -897,323,008 |
| 64 MiB double-buffered full-host-bank streaming physical margin | 227,979,264 | -1,031,540,736 |

The first candidate is the kernel's native `ttm.pages_limit` configuration,
not an assumed need for a new streaming runtime. The exact running-kernel
[source inspection](../native-gtt-policy/source-inspection.json) identifies
that initialization contract. `native-gtt6g-capacity.json` is a hypothetical
arithmetic case: no parameter or boot state changed, and configured size is
not measured usable capacity. An attended boot, actual usable-map requery,
MemAvailable checks and real allocation/visibility/graph proofs remain needed.

Both plans also report an **unimplemented** bounded file-backed alternative
that has capacity margin. A full host-resident bank has arithmetic margin for
PTQ with 64 MiB slots; PQ2 needs nonresident file backing or a different
independently validated layout. None establishes transport speed or numerical
correctness of a streaming executor. The complete model remains on one
inference device, with the original codec/scale bits, FP16 KV, FP32 state and
16K context. No claim that 27B is impossible on PS4 follows from the observed
Linux GTT limit.

## Commands and provenance

All commands ran through `fleet-exec strix-coordinator` with
`/home/tom/.local/bin/runtime-test --` and the existing pinned Nix development
shell. Scratch: `/tmp/bonaire-overnight-27b/source`. No Nix build was required
for this CPU lane; no work ran on NAS or the PS4.

```sh
python3 engines/bonsai27b/build_oracle.py --out /tmp/bonaire-overnight-27b/oracle-bound.so
python3 -m unittest discover -s tests -p test_bonsai27b_plan.py -v
python3 engines/bonsai27b/verify_io.py \
  --model /tmp/bonaire-models/Ternary-Bonsai-2.5-27B-PTQ1_0.gguf \
  --inventory packages/inventories/bonsai-27b.json \
  --prepared /tmp/bonaire-prepared-dec04-v4/bonsai-2.5-27b-ptq \
  --oracle /tmp/bonaire-overnight-27b/oracle-bound.so \
  --out /tmp/bonaire-overnight-27b/ptq-final
```

The PQ2 command uses the matching `PQ2_0.gguf`, `bonsai-27b-pq2.json`,
`bonsai-2.5-27b-pq2` and a separate `pq2-final` output. An initial run also
passed before adding the source-bound oracle manifest and tightening host
metadata accounting; the preserved final receipts bind the final source.
