# Pack of Pups v2 router selection

Launch one 256-lane workgroup (four wave64 waves) for one token at one layer.
The 32-byte kernarg block contains four disjoint, aligned 64-bit addresses in order.

| Offset | Buffer |
| --- | --- |
| 0 | 256 raw IEEE FP32 logits read as uint32 words |
| 8 | Eight uint32 local expert IDs, highest score first, lower ID first on ties |
| 16 | Eight FP32 softmax weights in that same order |
| 24 | One uint32 validity flag |

Wait for logits before submission and fence the output before reading it.
Accept only flag 1. NaN or infinity anywhere returns flag 0, all IDs UINT32_MAX
and zero weights. Never issue reads for a rejected route. Add 256 times
the zero-based layer to each valid ID for bank lookups. Preserve the slot order
when passing weights to loyal_mix. The shared expert has a separate gate.

Integer keys preserve finite logit order under fast math, including subnormal
values, and both signs of zero tie. Each lane stops counting at rank eight.
The winning lanes publish their raw bits in LDS for a maximum-subtracted
softmax over only the eight selected experts. The fixed launch uses 1,120
declared LDS bytes and no scratch. Clang warns about local memory in the
generated non-kernel helper. The entry descriptor reserves 1,536 bytes.

The [Strix HIP check](lab/receipt.json) covers synthetic inputs and all 40
CPU reference logit vectors at the final position of the recorded coding
prompt. All ordered IDs match a stable FP64 sort. Softmax weights differ by
at most 4.11e-8. These checks cover selection only. The dense projection into
logits, dispatch integration and PS4 performance remain separate gates.

On Strix with the pinned compiler environment, use a fresh output directory.
Omit the optional external logits file for a synthetic-only run.

```sh
runtime-test -- python3 -m references.loyal_trace "$DONOR" "$CACHE" qualification/evidence/2026-12-21/loyal/coding.json "$OUT/coding.jsonl" --router-tail "$LOGITS"
runtime-test -- python3 tools/compile/compile_bundle.py kernels/loyal-router/router.cl --out "$OUT/native"
runtime-test -- python3 tools/compile/compile_lab.py kernels/loyal-router/router.cl --out "$OUT/lab"
runtime-test --allow-gpu /dev/dri/renderD128 -- python3 kernels/loyal-router/check_hip.py "$OUT/lab" --logits "$LOGITS"
```
