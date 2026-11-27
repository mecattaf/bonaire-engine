# Source and fixture findings

MEASURED on Strix CPU: complete 9B and 27B PTQ/PQ pairs have identical trits
and FP16 scale bits, with exact C/MLX/numpy agreement and reversible t1p repack.
The 9B covers 202 matrices, 69894144 blocks and 8946450432 weights; the 27B
covers 402 matrices, 209920000 blocks and 26869760000 weights. Raw receipts
name every source/tensor digest. All four whole-file SHA-256 values match pins.

MEASURED: the 9B contains 89 subnormal FP16 scales and the 27B contains 532.
Neither contains zero or nonfinite scales. A half decoder that flushes
subnormals changes the published weights. Explicit half-subnormal boundary
fixtures pass the source-retargeted GPU PTQ operators; Bonaire still needs its
own qualification.

SOURCE: the pinned official Ornith Q4_K_M header has 33 physical layers,
including one next-token prediction layer. The trunk has 32. Its alpha/beta
weights are Q4_K, including the 32-by-4096 gates, rather than Bonsai's F32.
The descriptor preserves these source codec facts and leaves MTP off.

SOURCE: the pinned MLX importer reorders V/Z/alpha/beta/A/dt/conv rows once.
Its folded `ssm_out` weights already expect grouped inputs when
`prism.hadamard.gdn_v_grouped=true`; it rejects ungrouped folded outputs.
Both Bonsai headers set that flag. A second output-column permutation would
corrupt their basis. [Pinned importer](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py).

MEASURED: actual Bonsai9B recurrent block0 and attention block3 pass the
declared full-block endpoint checks at1/64/16384 with external independent
input vectors. The attention fixture writes all16384FP16 cache positions.
The recurrent source needed a stable softplus/expm1/FMA correction: its
original16K state-drift failure remains retained. The fixed formal state NMSE
is4.1036226127998834e-13 against the unchanged1e-12 drift ceiling. These
are selected layer fixtures, with complete source/module/Git bindings.

## Unknowns and proposed defaults

B1 coverage beyond these9B fixtures, B2 whole-model logits, R5 quality and
console qualification remain open. Strix source parity supplies no PS4
performance claim. Package recipes remain blocked until their explicit
missing providers and proofs arrive.
