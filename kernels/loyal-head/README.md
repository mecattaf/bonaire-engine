# Loyal 6GB Q3_K vocabulary projection

`loyal_q3k_head` computes all 248,320 logits for a single token in one dispatch. It consumes the original GGUF bytes of `output.weight` directly. Both the Apache-2.0 [LoyalAI original](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693) and the [6,163,839,520-byte CHiPS file](https://huggingface.co/Kujirachan/Loyal-6GB-CHiPS-Abliterated-GGUF/tree/e2f80708564863b636f2a32a1fa4366af178db2f) have the same head digest. This projection takes the final RMS-normalized vector including the learned norm weights. Skip the Hadamard transform for this tensor.

## Dispatch

Use exactly 248,320 groups of 64 lanes. Bind separate global buffers using three 64-bit pointers. The caller must validate buffer extents, align each address to at least its scalar element alignment and wait for final normalization to complete.

| Kernarg byte offset | Buffer | Bytes |
| --- | --- | ---: |
| 0 | Q3_K weights, 20 blocks of 110 bytes per row, 2-byte aligned | 546,304,000 |
| 8 | FP32 input, 5,120 values | 20,480 |
| 16 | FP32 logits, one per vocabulary row | 993,280 |

The wave computes one row. Its halves alternate even and odd blocks. Within each block, 32 lanes each decode eight weights using the MIT-licensed [GGML Q3_K format](https://github.com/ggml-org/llama.cpp/blob/50283ac0e2d0eb3ff3b7b12cbf24cb46ffad9abb/ggml/src/ggml-quants.c). Each lane reuses the packed scale bytes and applies the block's FP16 multiplier once to its FP32 partial dot. Five swizzles and one cross-half read complete the reduction. The gfx704 entry uses 38 VGPRs, 34 SGPRs, zero scratch and zero LDS. There is no decoded matrix allocation.

## Verification

The [gfx1151 wave64 run](lab/receipt.json) checks both files against the pinned GGML CPU decoder and FP64 dot products. The probe uses one synthetic hidden vector with seed 42 and each file's final norm weights. The logits matched between files bit for bit. Both runs matched the oracle's ordered top ten, with normalized mean squared error 1.053e-14 and maximum absolute error below 1.15e-6. This checks only the output projection. Earlier layers can give different hidden vectors for the two models.

The [gfx704 bundle](../../qualification/evidence/2026-12-21/loyal/head-audit/receipt.json) and [Linux VM bundle](../../qualification/evidence/2026-12-21/loyal/head-vm-audit/receipt.json) passed CLRX instruction checks and byte-exact reassembly. Only six descriptor ATC bits differ. Console execution, end-to-end inference and timing remain unverified.

Rebuild in a fresh directory using the pinned tools. Run the HIP step in the Strix GPU-enabled private test runtime with the [CPU reference](../../references/loyal_dense_io/README.md) build of `libggml-base.so`.

```sh
python3 tools/compile/compile_bundle.py kernels/loyal-head/head.cl --out "$BUILD/native"
python3 tools/compile/compile_lab.py kernels/loyal-head/head.cl --out "$BUILD/lab"
python3 kernels/loyal-head/check_hip.py "$BUILD/lab" "$GGML_BASE" "$ORIGINAL" "$CHIPS"
python3 -m unittest discover -s tests -p test_loyal_head.py -v
```
