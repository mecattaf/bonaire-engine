# Numerical check of a learned Qwen4 recurrence bridge

**The public bridge is available and its equations run on Strix.** We
loaded its 46 FP32 tensors and compared all five operations at each of
the three trained extra-pass settings against a separate FP64 calculation.
The worst absolute difference was **6.42 × 10⁻⁷ or less**. The inputs were
two synthetic positions. This checks our implementation of the published
equations. It does not show that the upstream implementation emits the
same logits, or that [looping Pups](PUPS-LOOPED.md) improves answers.

## Inputs and provenance

The [reader](../references/loyal_memory/bridge.py) is offline. It verifies
the exact [configuration](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/blob/1574631bdf25566d969a65292cc41234da4228c8/ckpt_best.json)
and accompanying `ckpt_best.safetensors` by length and SHA-256 before
decoding, then checks tensor names, shapes, FP32 type and finiteness.
Only the standard Safetensors reader loads the tensors. The input files
are external to this repository. No donor program was executed, no
base checkpoint was loaded for this check, and no weights were edited.

| Item | Observed value |
|---|---:|
| Canonical file on disk | 51,253,824 bytes |
| FP32 scalars | 12,812,288 |
| Factor, normalization and gate payload | 51,249,152 bytes or 48.875 MiB |
| Same count at two bytes each, hypothetical | 24.4375 MiB |

The [release card](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/blob/1574631bdf25566d969a65292cc41234da4228c8/README.md)
lists several formats, including folded gates and stripped tensors.
The canonical [file listing](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/tree/1574631bdf25566d969a65292cc41234da4228c8)
and the tensor data agree on the larger size. The published 24.4 figure
is unsuitable for reserving memory for this exact file. This Python probe
can transiently hold both serialized and decoded data.

## Equations

We independently implemented the [workspace
entry](https://github.com/jasontitus/loopedqwen-next/blob/00fbcb878cb99119cfd39672d380fdee4a91664e/src/looped_qwen_next/loop_math.py#L177-L309)
and [four mixers](https://github.com/jasontitus/loopedqwen-next/blob/00fbcb878cb99119cfd39672d380fdee4a91664e/src/looped_qwen_next/loop_math.py#L312-L409)
from Jason Titus's MIT-licensed implementation. Each position has four
streams of 2,048 FP32 values. Compute the following separately in each
stream, with learned scale offsets *w* and epsilon 10⁻⁶.

```text
R(x)       = sqrt(mean(x²) + epsilon)
N(x,w)     = x / R(x) * (1 + w)
match(x,y) = x * R(y) / R(x)
```

For total passes *T* and extra pass *p* starting at one, use
`tanh(base + pass[p-1] + remaining[T-1-p])` elementwise for each gate.
[The donor's slot convention](https://github.com/jasontitus/loopedqwen-next/blob/00fbcb878cb99119cfd39672d380fdee4a91664e/src/looped_qwen_next/loop_math.py#L105-L114)
maps T=2 to (0,0) and T=3 to (0,1) followed by (1,0). Thus T=2 and
T=3 already diverge at the **first** repeat. The oracle rejects
untrained horizons. T=1 bypasses the bridge completely.

Let *a* be the retained prelude output and *s* the previous pass's
post-layer-27 state. At entry to the repeated layer 12, compute

```text
u = N(s, w_s)
v = N(a, w_a)
d = B A concat(flatten(u), flatten(v))
output = a + g_state * (match(u,a) - a) + g_mix * match(d,a)
```

The two inputs to the rank-128 projection are concatenated in that
order. Reshape each projection result into four streams before matching.
Immediately **before** each of layers 15, 19, 23 and 27, combine the
current state *x* with the same previous exit *s* using that layer's
own weights.

```text
d = B A flatten(N(s, w))
output = x + d_kappa * x + gamma * match(d,x)
```

These formulas use already activated gates. There is no layer LoRA or
contrastive adjustment in this arm. The matrix products require
128 × (16,384 + 8,192) plus 4 × 128 × (8,192 + 8,192), or **11,534,336
multiply-accumulates per token per extra pass**, before gate and
normalization work or the repeated decoder blocks.

## Validation

The [receipt](../qualification/evidence/2026-12-21/loyal/bridge/check.json)
covers 15 operations. Each operation receives synthetic inputs directly.
The two positions have different stream magnitudes and one previous
stream is zero. FP32 uses batched matrix products. The FP64 calculation
processes one position at a time, adds stream contributions separately,
reorders the gate additions and uses a different algebraic expansion
for interpolation. The comparison requires a nonzero effect on these
inputs and maximum absolute error below 10⁻⁵. Both calculations follow
the same written specification and can share an interpretation error.

Use a separate directory containing only the two pinned files. With
NumPy 2.5.1 and safetensors 0.8.0 available on compute, set
`PUPS_BRIDGE_DIR` to that directory. Run in an isolated runtime from the
checkout with a fresh output path.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B -m references.loyal_memory.bridge \
  "$PUPS_BRIDGE_DIR/ckpt_best.json" "$PUPS_BRIDGE_DIR/ckpt_best.safetensors" \
  "$OUT/check.json"
python3 -B -m unittest discover -s tests -p test_loyal_bridge.py -v
```

Six tests passed on Strix. Without the directory, the real-tensor test
skips. The remaining tests check slot selection, invalid inputs, zero
gates, stream-specific synthetic gates and the archived receipt. The
oracle does not reproduce BF16 activation casts, device kernels, the
full decoder, prompt handling, or benchmarks.
