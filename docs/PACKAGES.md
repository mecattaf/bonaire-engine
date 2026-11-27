# Source weights, prepared models and preservation previews

GitHub stores the engine, preparation tools, kernel sources, tests and receipts.
Large model weights belong on Hugging Face. A custom packing format does not
require putting weights into the source repository.

The current design prepares a published GGUF into a Bonaire-oriented payload:

| File | Purpose |
| --- | --- |
| `weights.bin` | One losslessly repacked copy of the published tensor data. The PTQ tiled layout and required head permutations change physical arrangement while preserving trits, scales, codecs and logical tensor values. |
| `model.idx` | Versioned `BNR-MODEL-IDX-1` tensor offsets, types, shapes, layouts, conventions, transform metadata and source/import/packed digests. |
| `kernels.bin` and manifest | Offline-compiled gfx704 PKRN instructions, numerical interfaces, ABI/resources and source/compiler identities. |
| Tokenizer, chat template, ledger and fixtures | Text identity, memory budget, compatibility and validation evidence. |

The model remains the same published checkpoint and precision. Preparation is
not training or another quantization. A runtime could instead read GGUF and
prepare layouts at load time; this implementation moves that work offline so
the constrained console can load the prepared representation directly.

## What exists now

The format, exact repacker, descriptors, kernel bundles and selected numerical
proofs exist. **No complete published-model `weights.bin`/`model.idx` package
has been emitted.** The assembler refuses missing graph/provider/convention
and full-model proofs. The five GGUFs that were validated remain unchanged
upstream files, identified by revision, size and SHA256 in
[the source-weight catalog](../preservation/selected-models.json).

Tom has authorized publishing imperfect work for preservation. The three
public Hugging Face repositories therefore contain **preparation previews**:
compiled kernels, metadata, blocked recipes, source and evidence. Their format
is `BONAIRE-RESEARCH-PREVIEW-1`, with `contains_weights:false` and
`inference_supported:false`. They do not claim to be runnable Bonaire models.

[The preservation catalog](../preservation/catalog.json) pins each uploaded
preview revision and checksum manifest. It also records the shared lab archive
and historical-module recovery addendum on GitHub Releases. Every declared
preview file was downloaded again and checked after publication.

## Next delivery

Complete the published graph, embedding/head/sampling and bounded prefill, then
emit the actual packed model payload on Hugging Face. Keep publication and
readiness separate: an incomplete preview can be public while runnable-package
and PS4 qualification gates remain open. The same numerical preservation rules
apply to both.

The repository and linked public artifacts preserve our authored work without
requiring the old temporary checkouts. Original model files, Nix packages,
external SDKs and hardware remain declared dependencies; this is not an offline
copy of those upstream projects or a complete PS4 operating-system image.

## Unknowns and proposed defaults

Whole-model execution and PS4 qualification remain open. Source weights stay
at their exact upstream pins until a prepared payload exists. Model-specific
licenses remain separate from the GPL-3.0 adaptation software. Gufo is reference
only and introduces no host or plugin dependency.
