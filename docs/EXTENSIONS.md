# Bonaire model extensions

A Bonaire extension groups a model's source identity, preparation recipe,
license provenance and validation evidence. Version 1 is declarative metadata
for the original 2013 PS4, Liverpool and the existing gfx704 static package
contract. It does not install native modules or claim a stable binary ABI.

The engine remains standalone. A contributor can maintain model-specific
preparation and kernels separately while using the common allocator, bounded
submission rules and qualification gates. Gufo's organization is the reference;
its server, C++ ABI, HIP runtime and scheduler are not dependencies.

## Inspect the current catalogue

```sh
python3 tools/extensions.py check
python3 tools/extensions.py show ternary-bonsai-2-9b
```

`extensions/entries/*.json` are the editable records.
`extensions/index.json` is generated from them. Every record fixes:

- An extension name, version and accountable maintainer.
- The exact Git revision and SHA-256 digest of its source tree.
- One published weight file, including its Hugging Face revision, byte count
  and SHA-256. A different quantization requires its own identity.
- Source and model-weight licenses, with independent provenance links.
- The original-console target and a hash-bound assembly recipe, when one
  exists. A model without a graph recipe leaves this field `null`.
- A prepared-weight receipt, when exact conversion has completed.

The JSON Schema in `extensions/schema.json` describes the manifest shape.
`tools/extensions.py` also checks referenced bytes, safe paths and prepared
receipt semantics. It uses only Python's standard library. None of its
commands downloads artifacts, executes extension code or opens a GPU.

## Preparation and inference are separate

The catalogue computes its state; contributors cannot supply an arbitrary
readiness string. A record without prepared evidence is `research`.
`prepared` requires a hash-bound `BONAIRE-PREPARED-WEIGHTS-RECEIPT-1` receipt
whose reconstructed full source has exactly the pinned source hash and size,
and which identifies every required payload file. The receipt must explicitly
set `contains_weights:true` and `inference_supported:false`.
An extension name and its prepared artifact's package ID may differ; the
receipt must still identify the exact same published source file and codec.

`BONAIRE-PREPARED-WEIGHTS-1` uses `weights.bin`, `weights.index.json`,
`source.header.bin` and `source.padding.bin` to preserve the complete published
GGUF reversibly. `BNR-WEIGHT-IDX-1` is an offline preparation index. It is not
the runnable package's `BNR-MODEL-IDX-1` and does not replace `model.idx`.
The preparation receipt can be committed; large payloads stay outside Git.

Version 1 always reports `inference_supported:false` and
`console_qualified:false`, even for prepared weights. The existing
`packages/build_package.py` still requires graph, convention, provider,
tokenizer, capacity and numerical proofs. Actual-console A1–A5 gates remain
separate. A metadata check or successful whole-file reconstruction cannot
pass those gates.

## Add a model

1. Pick a published checkpoint and preserve its precision and numerical
   conventions. Pin the source revision, file size, whole-file SHA-256 and
   license. Record unavailable graph operations as blockers.
2. Keep the loader, tokenizer, template, numerical reference, kernel sources
   and model fixtures with the model's adaptation. Reuse an existing common
   operation only when its numeric interface is an exact match.
3. Use the existing inventory, descriptor and preparation tools. Run the
   converter and independent reconstruction verification on compute. Commit
   the sanitized receipt, never the weight payload or a private staging path.
4. Create `extensions/entries/<package>.json` using the existing records as
   examples. Bind an exact committed source tree and actual evidence hashes.
   Leave `recipe` and `prepared_receipt` null when their work is incomplete.
5. Regenerate and validate the catalogue:

   ```sh
   python3 tools/extensions.py index
   python3 tools/extensions.py check
   python3 -m unittest discover -s tests -p test_extensions.py
   ```

6. Submit a pull request containing the source and recipe delta, independent
   tests, failed cases, license changes and the exact reproducible commands.
   Maintainer review covers the source; numerical and hardware evidence has
   its own stated scope. Catalogue inclusion is not a quality endorsement.

All compilation and substantial validation follow the repository's compute
and runtime-isolation rules. Nothing about an extension authorizes its code
to run on an unattended PS4 or to change the console's fan, clocks or kernel.

## Verify the source snapshot

Use the checkout containing the catalogue entry as the verifier and manifest
root. Export the recorded provider/preparation revision into a separate clean
source directory. That earlier source commit can contain the previous
catalogue because the source pin is added in a later commit.

```sh
python3 /absolute/path/to/catalogue/tools/extensions.py digest /absolute/path/to/clean-source
python3 /absolute/path/to/catalogue/tools/extensions.py \
  --root /absolute/path/to/catalogue \
  verify-source ternary-bonsai-2-9b /absolute/path/to/clean-source
```

The digest follows Gufo's path-component ordering: each relative POSIX file
name, a NUL byte, then its contents, excluding the root `.git` directory.
Bonaire additionally refuses symlinks. `verify-source` compares local bytes
with the declared digest; it does not fetch the Git revision or certify its
remote provenance. Normal `check` and the generated catalogue therefore keep
`source_digest_verified:false`.

A `git archive` export avoids local build outputs, Python bytecode and a
worktree's regular `.git` metadata file entering that digest. Keep generated
files outside the exported source directory before verification.

Source pins describe the provider/preparation implementation, not a mutable
branch. The current entries bind preparation source checkpoint
`9c667c96a9fbf13275fc22b2788da8ceb5cc6767`, whose nine final prepared
receipts reconstruct the pinned model sources exactly.
When preparation code changes, commit that source first, then update the
catalogue's pin and digest in a later commit. This avoids embedding a digest
of a tree inside the tree it hashes.

## Contribution automation

Hosted pull-request checks can run the catalogue check and its adversarial
tests without weights or hardware. They must report skipped model and console
checks as skipped. An operator later runs an explicitly selected revision
through the console run card; its receipt is reviewed before any runnable
release claim. The [Gufo automation audit](GUFO-AUTOMATION.md) maps the useful
upstream contracts to this sequence.
