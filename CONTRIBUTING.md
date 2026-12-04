# Contributing to Bonaire

Contributions target the original 2013 PS4, Liverpool and gfx704. Start with
[the extension contract](docs/EXTENSIONS.md), [package formats](docs/PACKAGES.md)
and [Gufo's contribution lessons](docs/GUFO-AUTOMATION.md). Use your own
off-console compute host; formats and tools require no particular host name.
In Tom's fleet, follow [AGENTS.md](AGENTS.md) for Strix placement and runtime
isolation.

## Prepare one published variant

Keep model-specific loading, tokenizer/template, numerical references, kernels
and fixtures together. Preserve the published codec, logical values and scale
bits, FP16 KV, FP32 state and the 16K validation floor. Another quantization
gets its own entry; a shared architecture name does not prove equal graphs
or transform conventions.

Record the weight repository, immutable revision, filename, byte count and
whole-file SHA256. State its codec and link source-software and weight-license
provenance separately. Distinguish a publisher's advertised hash from an
independent local whole-file check. Keep large payloads and credentials out
of Git.

Use the existing inventory, descriptor and `packages/prepare_weights.py`
prepare/verify workflow in [PACKAGES.md](docs/PACKAGES.md). Run conversion on
compute from the exact committed tool sources. Retain independent numerical
references, affected shapes, negative controls and failed cases. Commit
sanitized receipts with payload/manifest hashes and full-source reconstruction
hash/size. Leave unavailable recipes or prepared receipts `null` and describe
the blockers.

## Bind source in two commits

1. Commit the provider/preparation implementation and its focused tests.
   Record that exact commit as the source revision used for preparation.
2. From a clean regular-file export of that commit, calculate its tree digest.
   In a later commit, add/update `extensions/entries/<name>.json`, bind the
   exact source revision/digest, recipe and receipt hashes, then regenerate
   `extensions/index.json`. Keep the implementation fixed during this step.

This avoids a source tree containing its own digest. The current catalogue
must verify the pinned provider; the provider's older catalogue may still
pin an earlier source. For the existing 9B entry, this exercised example uses
preparation checkpoint C3:

```sh
SOURCE_REV=9c667c96a9fbf13275fc22b2788da8ceb5cc6767
SOURCE_TREE=$(mktemp -d /tmp/bonaire-extension-source.XXXXXX)
git archive "$SOURCE_REV" | tar -xf - -C "$SOURCE_TREE"
python3 tools/extensions.py digest "$SOURCE_TREE"
python3 tools/extensions.py --root "$PWD" verify-source ternary-bonsai-2-9b "$SOURCE_TREE"
```

Its digest is
`sha256:c3d722e0dff453207f774c3b3f765ca18fdd91a2508fa95ad94d3913bc9c9c18`.
The verified entry remains `prepared`, with inference and console qualification
false. Use the actual provider revision for a new contribution. Digesting is
byte comparison; reviewers must also establish that the export came from the
claimed repository/commit. Symlinks and untracked build/cache files do not
belong in that clean export.

From the catalogue checkout, regenerate and check metadata:

```sh
python3 tools/extensions.py index
python3 tools/extensions.py check
```

Review the generated diff. The checker reads metadata and referenced evidence;
it does not fetch models, execute provider code or test inference. Include
exact reproduction commands, tool versions, result scope and remaining
blockers in the pull request.

## Review and qualification

`BONAIRE-PREPARED-WEIGHTS-1` and `BNR-WEIGHT-IDX-1` preserve source weights.
They do not supply the runnable `BNR-MODEL-IDX-1`/`model.idx` contract.
Catalogue v1 derives `research` or `prepared` and always leaves
`inference_supported` and `console_qualified` false. Full graph, tokenizer,
provider, capacity and numerical gates remain separate.

Hosted Actions run CPU/schema/fixture checks without model downloads or a
console. Fork checks use read permissions and no publishing secrets; candidate
code must never run with a write token. Missing-weight and hardware checks
must be reported as skipped. Source/license review, numerical quality and
physical qualification have distinct evidence.

Hardware work enters a maintainer-selected, manual original-PS4 queue after
its physical and thermal prerequisites. Bind each run to exact source,
artifacts, model, CUH/firmware, kernel/driver, fan setting and context; follow
the existing run card and retain abort evidence. A community PR does not
schedule console execution.

Catalogue v1 is an offline package contract. A future source API must state
its compatibility version independently from engine releases; a native
provider ABI would additionally need an exact host/build contract. Proposals
must identify a concrete provider need and migration, while keeping the
runtime standalone. The current workflow needs no module installer, automatic
registry writer or background service.
