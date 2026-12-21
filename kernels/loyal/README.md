# Pack of Pups v2 routed expert kernels

[The upstream Apache-2.0 decoder](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py)
defines the ternary digits, levels, signs and rotation. These kernels compute
one token's selected expert contribution. The caller supplies the input,
eight expert IDs, their final weights and verified cache slots. Router
selection, the shared expert, attention and the rest of the model are outside
this operation. No PS4 execution or speed measurement is recorded here.

The original packed streams feed the matrix-vector products directly. There
is no dense expansion, re-quantization, extra pruning or change to the scale
bits. Moving the orthonormal transform from weights to activations saves
one transform per weight row. It preserves the mathematical expression before
the upstream export casts each transformed weight to BF16. The GPU computes
in FP32. That difference and reduction order can change values relative to a
BF16 export. The lab check compares against the packed expression only.

## Dispatch and ABI

Use wave64 and one-dimensional groups with Y and Z counts of one. Pass
little-endian 64-bit GPU virtual addresses for pointers, naturally aligned
with 16-byte alignment for vector accesses. Use separate input and output
ranges and wait for each producer before its consumer. Every intermediate
in this table uses row-major FP32 storage.

| Order | Kernel | X groups | Local X | Output dimensions |
| --- | --- | ---: | ---: | --- |
| 1 | loyal_fwht | 4 | 256 | 2048 |
| 2 | loyal_gate_up | 8192 | 64 | 8 × 1024 |
| 3 | loyal_silu_up | 16 | 256 | 8 × 512 |
| 4 | loyal_fwht | 8 | 256 | 8 × 512 |
| 5 | loyal_down | 16384 | 64 | 8 × 2048 |
| 6 | loyal_mix | 8 | 256 | 2048 |

**loyal_fwht** takes three addresses (input, signs, output) at byte offsets
0, 8 and 16 followed by a uint32 block count at 24. Use 4 for the 2048-wide
shared input or 1 for the eight separate 512-wide hidden rows. Each group
performs one normalized 512-element Walsh-Hadamard transform, followed by
multiplication by the signs for that block. The published sign vector spans
one row and repeats across rows. The kernel uses two 512-float LDS banks and
eight barriers.

**loyal_gate_up** and **loyal_down** take seven addresses in 56 bytes.

| Byte offset | Binding |
| ---: | --- |
| 0 | uint8 trit plane base |
| 8 | uint8 ratio plane base |
| 16 | FP16 scale plane base |
| 24 | uint32 offsets[8][4] |
| 32 | FP32 steps[4][81][4], 16-byte aligned |
| 40 | rotated input, 16-byte aligned |
| 48 | output |

Use the same cache arena address for all three plane bases with
[loyal_cache_route](../../engines/loyal/cache.h). The descriptor for each
expert contains the first trit **byte** offset, starting digit phase 0–4,
ratio **byte** offset and scale **element** offset. Gate/up and down require
different descriptor tables. The host must validate ranges and stream
identities before submission, establish GPU visibility and pin the slots
through the final reader's fence.

A single wave owns one output row. Each lane decodes four adjacent trits
per 256-column block, fetching a second byte only for a quartet spanning
two bytes. The table produced by [prepare.py](../../engines/loyal/prepare.py)
stores each of the 81 four-trit patterns times its signed step for each
two-bit code. The original FP16 block scale remains separate. Two-block
unrolling keeps the gate/up kernel at 31 VGPRs. The wave reduces via five
XOR swizzles and one cross-half lane read. The integer test checks all
295,245 possible valid byte pairs and starting phases.

[loyal_silu_up and loyal_mix](../loyal-activation/activation.cl) use pointer
arguments only. The first takes gate/up and hidden output, 16 bytes total.
For each slot, the first 512 gate values pass through SiLU and multiply
the following 512 up values. The second takes down output, eight FP32 routing
weights in dispatch order and the destination, 24 bytes total. It computes
the weighted sum without further normalization or inter-lane atomics.

## Reproduction on Strix

Use a fresh output directory in the pinned gpuLab environment, with the
source folder in PACK and the output of the preparation command in CACHE.
The Linux VM descriptor adaptations are separate from these canonical builds.
Only the gfx1151 sibling modules are submitted by this lab.

```sh
out=$(mktemp -d /tmp/loyal-shaders.XXXXXXXX)
runtime-test -- python3 tools/compile/compile_bundle.py kernels/loyal/pups.cl --out "$out/native"
runtime-test -- python3 tools/compile/compile_bundle.py kernels/loyal-activation/activation.cl --out "$out/act"
cmp "$out/native/kernels.bin" kernels/loyal/kernels.bin
cmp "$out/act/kernels.bin" kernels/loyal-activation/kernels.bin
runtime-test -- python3 tools/compile/compile_lab.py kernels/loyal/pups.cl --out "$out/lab"
runtime-test -- python3 tools/compile/compile_lab.py kernels/loyal-activation/activation.cl --out "$out/lab-act"
runtime-test --allow-gpu /dev/dri/renderD128 -- env OPENBLAS_NUM_THREADS=1 python3 kernels/loyal/check_hip.py "$out/lab" "$out/lab-act" "$PACK" "$CACHE"
runtime-test -- python3 tests/test_loyal_kernel.py -v
```

[The lab receipt](lab/receipt.json) covers eight layer-0 experts across
all five digit phases, a seeded external input and fixed route weights.
It compares GPU results to an independent dense FP64 Hadamard matrix,
radix division and FP64 expert evaluation from the original donor shards.
All six stages pass the 1e-10 normalized mean squared error threshold.
The final 2048-element mixture has NMSE 5.94e-14 and maximum absolute
error 2.13e-7. The test synchronizes dispatches for readback and does
not estimate throughput. The receipt binds the two lab manifests, which
contain the actual source and module hashes plus the build paths.
