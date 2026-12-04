# Model package pipeline

`prepare_weights.py` is the portable CPU path for reversible weight preparation.
It emits `BONAIRE-PREPARED-WEIGHTS-1`, with complete `weights.bin`, a distinct
`BNR-WEIGHT-IDX-1` index, the exact source GGUF header and all source padding.
Prism PTQ uses the 64-row t1p layout; Maple TQ1 uses its separate codec and
interleave. Other codecs retain their exact published blocks. An optional
existing descriptor binds the one-time head-row import, and every tensor is
inverted to reproduce the pinned whole GGUF SHA256 before publication.

For example, with the pinned Maple source already downloaded outside Git:

```sh
python3 packages/prepare_weights.py prepare \
  --source /path/to/maple-preview-TQ1_0-head-Q4_K.gguf \
  --inventory packages/inventories/maple-preview-tq1.json \
  --package maple-preview-tq1 --output /path/to/new-prepared-output
python3 packages/prepare_weights.py verify /path/to/new-prepared-output
```

Preparation needs Python and NumPy, and runs on ordinary CPU hosts. Operator
workflows choose the preparation machine; the format has no private hostname
requirement. Outputs must be new directories outside the source checkout.
The converter freezes its source closure and refuses publication if those
files change during the run. Prepared weights always declare
`contains_weights:true` and `inference_supported:false`. They have no native
`model.idx`, compiled graph or console qualification. The existing runnable
assembler's graph, provider, convention and numerical gates below remain in
force. The 2B Bonsai source has a different tied-head/Hadamard-v2 convention;
its source-order preparation does not bind it to the 9B graph.

`gguf_inventory.py` records a pinned source's complete tensor table with bounded
HTTP ranges. A published LFS SHA is recorded separately from a locally verified
whole-file hash. `build_descriptor.py` derives qwen35 shapes and conventions;
it separates Ornith's 32 trunk layers from its one MTP layer.

`build_package.py plan` binds exact numeric interfaces to compiled kernel
providers, validates their PKRN hashes/ABI, verifies named numerical receipts,
checks per-tensor import actions and writes the capacity ledger. Missing
providers, tokenizers or proofs produce exit 30 and a blocked plan. The three
checked-in recipes currently remain blocked at graph/convention/fixture gates.

Example provisional G-config plan on Strix:

```sh
python3 packages/build_package.py plan packages/recipes/ternary-bonsai-2-9b.json \
  --memtotal 8167576371 --output /tmp/bonaire-9b-package-plan.json
```

The default OS allowance is 400 MiB. The ledger includes resident packed
weights, alignment, FP16 KV, FP32 recurrent/convolution state and bounded
workspace. It labels capacity provisional until the operator supplies A1/A3.
Only 16K through 24K on one console is accepted. MTP and embedding streaming
require separately qualified recipes.

Assembly revalidates every input and the whole source hash. Outputs are
restricted to a directory outside the checkout on Strix. It streams exact
64-row PTQ tiles into the shared t1p layout, preserves all FP16 scale bits and
F32 tensor bytes, statically combines selected kernel bundles, and writes
`weights.bin`, `model.idx`, `kernels.bin`, tokenizer, ledger, fixtures and a
manifest hashing every payload file. No artifact is downloaded at boot.

`model.idx` is explicitly versioned JSON (`BNR-MODEL-IDX-1`), with typed tensor
offsets/layouts, source/import/packed digests, reversible row maps and complete
Hadamard metadata. It is the published-model interchange format; the unchanged
Garlic control continues to use its original PMQ5 index.

The import maps V/Z/alpha/beta/A/dt/conv rows to grouped order once. Folded
Bonsai `ssm_out` columns are already grouped when the published metadata says
so; applying the permutation again is rejected. Norm and `ssm_a` values are
copied unchanged. The unsigned, unrotated alpha/beta input is preserved.
Official Ornith stores alpha/beta in Q4_K, which is retained. Its K-quant repack
and unfurled grouped-column import remain explicitly unsupported.

## Unknowns and proposed defaults

The recipes do not claim full B4 or runnable model packages: B1 layer/state,
B2 logits, complete provider coverage, pinned tokenizer and convention-import
receipts remain required. No console gate is passed by static assembly.
