# Jaguar CPU kernels for Pack of Pups

On a single Strix Halo core the new expert projections took about 39% of the previous CPU time per vector. The whole-model gain depends on how long the console spends waiting for the HDD and on how it schedules CPU and GPU work. These are isolated laboratory results. A PS4 measurement is still needed.

| Kernel | Width | Batch 1 speedup | Batch 64 speedup |
| --- | --- | ---: | ---: |
| Ternary expert | 512 / 2048 | 2.55–2.59× | 1.21× |
| Shared U8 | 256 to 8192 | 1.93–2.10× | 1.44–1.72× |
| BF16 router | 2048 | 1.78× | 1.57× |
| Signed H512 | 512 / 2048 | 5.47–5.92× | measured per vector only |

## How the code preserves the model

* Each group of 16 expert weights consumes one ratio byte and advances the starting position in a five-trit byte by one. [project.h](../engines/loyal/pups/simd/project.h) specializes the five starts, keeping the original quartet table, scales and FP32 addition tree. Four 128-bit accumulators preserve the two original 256-bit lanes. Multiple tokens can share each decoded row.
* [dense.h](../engines/loyal/pups/simd/dense.h) pairs each U8 code with high byte 0x64. F16C expands this exact half to 1024 + code. Subtracting 1151 restores the original zero point. After scaling, a signed power of two adjusts FP32 spacing to one BF16 step. Adding then subtracting this bias rounds once to nearest even. This requires nearest-even arithmetic with contraction and reassociation disabled. Tests compared every finite FP16 scale pattern and every U8 code with the original conversion after scale clamping, covering 16,252,928 combinations. The BF16 router uses direct bit expansion.
* [rotate.h](../engines/loyal/pups/simd/rotate.h) groups butterfly stages in registers. Applying the original signs and normalization during the final stores preserves their order. The projection tests compare output bits, including the sign of zero.

There is no new quantization, disk layout or persistent weight copy. The kernels use AVX1 and F16C with AVX2 and FMA disabled.

## What transferred from public projects

These are independent implementations. No donor source was imported.

* [riir-infer-watch](https://github.com/riir-ai/riir-infer-watch/blob/3bfbbc562a007c53f9b45653f00941b238fae91c/src/pack.rs#L915-L956) provides a second reading of the Pups packing format. Its [streaming experiment](https://github.com/riir-ai/riir-infer-watch/blob/3bfbbc562a007c53f9b45653f00941b238fae91c/.benchmarks/003_p3_streaming_cell.md#L59-L88) also motivates measuring single-token and batched reuse separately. The timing table above uses our own measurements.
* [T-MAC](https://github.com/microsoft/T-MAC/blob/b7dd3dc51e69f7ebf25d6c1176f8824b2266eced/python/t_mac/intrins/lut_ctor.cc#L39-L45) and [BitNet](https://github.com/microsoft/BitNet/blob/0b341e582afbf9e1011f24744b554c96a3477eb5/include/bitnet-lut-kernels.h#L300-L318) suggest moving repeated arithmetic into tables and specializing packed positions. Pups already supplies a weight table. Keeping it avoids changing activations. The [llama.cpp ternary dot](https://github.com/ggml-org/llama.cpp/blob/30b3543c9438d7a05f3e085a2e232e2b071ad974/ggml/src/ggml-cpu/arch/x86/quants.c#L1505-L1535) expects a different format and quantized inputs.
* [llamafile](https://github.com/mozilla-ai/llamafile/blob/1511897085c84117385e6754637dd8ad8eacdfbf/llamafile/tinyblas_cpu.h#L497-L605) illustrates register blocking to reuse data across a tile. The dense prefill path pairs two rows and two tokens when both rows fit the existing 32 KiB scratch.
* [XNNPACK](https://github.com/google/XNNPACK/blob/b6da884663ca8366c355a8386d668461e38b51c7/src/xnnpack/simd/f32-neon.h#L207-L211) uses a constant bias for rounding. The U8 kernel derives the bias from each scaled value's exponent to match BF16 precision.
* [TernOCL](https://github.com/libxsmm/TernOCL/blob/2af345e4e19061d398c24ca6d558ebb82ac22d51/hadamard/hadamard_fwht.cl#L63-L85) groups Hadamard butterfly operations. Here that principle maps to x86 registers with Pups sign placement.

## Reproduce

The [expert and rotation measurements](../qualification/evidence/2026-12-21/loyal/simd/experts.jsonl) cover 16 expert slots spanning all five packing phases and two sign vectors. The [dense measurements](../qualification/evidence/2026-12-21/loyal/simd/dense.jsonl) use layer zero. Both use deterministic test activations with real weights from [revision 0fd0bfd](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66). The numerator and denominator are separate medians from alternating baseline and candidate runs, seven trials for projections and fifteen for rotation. Input preparation and disk reads are outside the timings. Host load was uncontrolled.

Use an empty compute-side build directory. Export ROOT pointing at the checkout, CACHE at the verified Pups directory with source and bank subdirectories, and CC, CXX and OBJDUMP for the musl toolchain. The run used GCC 16.2.0 on CPU 11 of a Ryzen AI MAX+ 395. The build performs synthetic tests and a [Jaguar ISA audit](../qualification/evidence/2026-12-21/loyal/simd/simd-audit.json).

```sh
runtime-test -- bash "$ROOT/engines/loyal/pups/simd/build.sh"
runtime-test -- taskset -c 11 ./test-pups-simd "$CACHE/bank"
runtime-test -- taskset -c 11 ./test-pups-simd --dense "$CACHE"
```
