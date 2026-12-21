# Original Loyal 6GB dense projections

Two single-token kernels consume the unmodified [LoyalAI/loyal-6gb](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693) GGUF (Apache 2.0). Their conventions follow the pinned llama.cpp implementation (MIT) in [ggml-common.h](https://github.com/ggml-org/llama.cpp/blob/1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c/ggml/src/ggml-common.h) and [dequantize_row_tq1_0](https://github.com/ggml-org/llama.cpp/blob/1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c/ggml/src/ggml-quants.c), plus the [Loyal explicit-post patch](https://huggingface.co/LoyalAI/loyal-6gb/blob/5a1e0aadca6e25468146e0ef18e1f191102de693/runtime/llama-cpp-explicit-post.patch).

| Entry | Arguments in order | Groups × lanes | LDS |
| --- | --- | --- | --- |
| loyal_h1024 | FP32 input, FP32 signs, FP32 rotated | width / 1024 × 256 | 8192 B |
| loyal_tq1_mv | native weight bytes, FP32 rotated, FP32 output, uint32 blocks per row | rows × 64 | 0 B |

Bind three separate 64-bit pointers at offsets 0, 8 and 16. The GEMV scalar at offset 24 is width / 256. Bind only the selected matrix with a naturally aligned base. The host must validate extents before dispatch, supply inputs in GGUF column order (including grouped GDN heads where applicable), synchronize the transform before projection and keep the input buffers live until completion.

The transform uses normalized 1024-point Sylvester butterflies, then applies each sign from the full-width vector. Stages 0–4 use half-wave swizzles, stages 5–7 use two alternating LDS arrays, and the final two stages combine each lane's four registers. An activation feeding several projections can share the rotated buffer when its column layout and signs agree. Only named matrices use this transform. The Q2_K embedding and Q3_K output head have different contracts.

Each half-wave decodes 256 values from 48 main code bytes, four tail bytes and the original little-endian half scale. The three spans cover 160, 80 and 16 elements in interleaved order. The shader multiplies each code by a power of three and wraps at eight bits before extracting its digit. It accumulates in FP32 without a decoded matrix or replacement quantization.

## Evidence

The [Strix receipt](lab/receipt.json) covers one complete matrix for each of the seven observed TQ1_0 shapes, 57,344 output rows in total. The checker verifies the original file digest, all 400 rotation names, and the same-source gfx1151 wave64 module. Synthetic vectors exercise the three published sign widths. All rotations matched the FP32 CPU butterfly reference bit for bit. The largest measured projection NMSE against independent GGML-order decoding and FP64 dot products was 1.88e-14. This leaves graph integration, full-model accuracy, Linux console execution and speed unverified.

Reproduce with the pinned tools on Strix from the checkout root. The lab invocation requires the GPU-enabled private test runtime and the project's HIP environment.

```sh
python3 tools/compile/compile_bundle.py kernels/loyal-dense/dense.cl --out "$BUILD/native"
python3 tools/compile/compile_lab.py kernels/loyal-dense/dense.cl --out "$BUILD/lab"
python3 kernels/loyal-dense/check_hip.py "$BUILD/lab" "$GGUF"
python3 -m unittest discover -s tests -p test_loyal_dense_kernel.py -v
```

[Canonical](../../qualification/evidence/2026-12-21/loyal/dense-audit/receipt.json) and [Linux VM](../../qualification/evidence/2026-12-21/loyal/dense-vm-audit/receipt.json) CLRX audits both round-trip byte-exactly. The Linux VM transformation changes six ATC descriptor bits. The compiler warns about LDS in a generated non-kernel helper. The disassembly's trap at text offset 0xc84 is in that helper, outside both exported symbol ranges (0–843 and 1792–2987). No gfx704 machine code was executed.
