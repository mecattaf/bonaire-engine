# Codec and transform oracles

`dequant_oracle.c` contains the exact `dequantize_row_ptq1_0` function from
PrismML-Eng/llama.cpp `43f31f400c66dd44ce52a044119db77c271fed06`,
`ggml/src/ggml-quants.c`, with a standalone IEEE binary16 conversion and
the published block structure. It is a codec oracle, not an inference runtime.
MIT; see LICENSE.llama.cpp.

`mlx_codec.py` is unchanged `runtime/codec.py` from
prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit
`aa432fd0e17612f6684e728d4d3c42b6656bcabb`. Apache-2.0; see LICENSE.mlx.
It imports numpy and does not require MLX or a GPU.

`references/fwht.py` follows the ordered F32 butterflies and pre-scaling of
Prism's `ggml/src/ggml-vulkan/vulkan-shaders/fwht.comp` at the same source pin.

`kquant_oracle.c` contains the Q4_K/Q6_K dequantization math from the same
`ggml-quants.c` pin, with explicit byte structures and IEEE half conversion.

`rope_oracle.c` specializes `ggml/src/ggml-cpu/ops.cpp`'s `rope_yarn` and
`ggml_mrope_cache_init` for the published Bonsai9B text convention: equal
T/H/W/E positions, 64 rotary dimensions, theta10000000, frequency scale1,
extension0, magnitude1, no frequency-factor tensor. It preserves `powf`,
`cosf`, `sinf` and the iterative F32 product. It is not a general vision,
scaled-RoPE or YaRN implementation. `build_rope.py` records the source,
compiler, shared object and runtime libm hashes with fast math disabled.
The attention fixture checks an independent Python table against this table
and records differences before using the pinned C table for GPU and oracle.

## Unknowns and proposed defaults

Synthetic exhaustive-byte fixtures qualify the decoder logic only. The R1
all-block cross-file comparison and R2 GPU execution remain separate gates.
