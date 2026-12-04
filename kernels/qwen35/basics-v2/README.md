# Bonsai2B block 512 transforms

This separate bundle contains `fwht_512` and `ifwht_512` for the published
Hadamard-v2 convention. Each workgroup transforms one contiguous 512-element
block. Sign widths 2048 and 6144 match the actual model; invalid widths return
before input/sign reads and leave output untouched. The caller validates
complete buffer ranges and supplies the correct number of groups.

Forward applies signs before the transform, inverse after it. Both use the
exact F32 constant `0x1.6a09e6p-5f` for normalized H512. The 2B vocabulary
head aliases the latent embedding table and reads the forward-transformed
final normalized hidden vector. The CPU fixture is separate from this native
bundle; its numerical result cannot promote these kernels beyond `builds`.

Pinned Clang 21.1.8 produced assembly and object in one compiler pipeline.
The PKRN bundle SHA256 is
`9128acbfdd14b80c034184b7e7e48df7b4ec8b8f00c6cfa8c70220b0006ee957`.
Both kernels use 256 threads, wave64, 2048 bytes of LDS and zero scratch.
Arguments are three GPU pointers at offsets 0/8/16 and a U32 sign width at 24,
for 28 bytes. The six-user-SGPR/SGPR4 kernarg convention is retained. The
resource and forbidden-instruction audits passed. No GPU was opened or used.

The semantic donor is PrismML-Eng/llama.cpp
`43f31f400c66dd44ce52a044119db77c271fed06`, with its MIT licence retained in
`references/prism/LICENSE.llama.cpp`. Workgroup organization follows the
repository's existing `kernels/qwen35/basics.cl`; that file and the previous
9B/27B bundles remain unchanged.

Offline reproduction on the declared compute host:

```sh
python3 tools/compile/compile_bundle.py kernels/qwen35/basics-v2.cl \
  --out /tmp/bonaire-bonsai2b-native
```

Actual GPU numerical execution, complete graph integration, 16K model
validation and original-console qualification remain pending.
