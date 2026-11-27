# Research archive, 27 November 2026

This directory preserves the planning context that preceded the implementation.
These are historical documents, not current qualification evidence or executable
operator instructions. Read the repository [status](../../STATUS.md),
[adaptation coverage](../../ADAPTATION-COVERAGE.md), package manifests and
qualification records for current behavior. The latest user decisions override
older proposals, time blocks and publication restrictions retained here.

The current scope is one complete model per PS4, a 24K ceiling, unchanged
published model precision, and explicit candidate versus PS4-verified evidence.
Older two-console model splits and 32K proposals are superseded. Public imperfect
model-package previews are authorized; that authorization does not turn missing
capabilities into completed qualification.

Start with the [original afternoon handoff](handoff-afternoon.md), then the
[feasibility synthesis](bonsai-feasibility/00-FEASIBILITY.md),
[Bonsai adaptation](BONSAI-ADAPTATION.md),
[repository contract](BONSAI-REPO-CONTRACT.md),
[unified runtime](UNIFIED-RUNTIME.md),
[FastFlow donor](FASTFLOW-DONOR.md) and
[Gufo donor](GUFO-PLUGIN-DONOR.md). These preserve the reasons for the custom
PS4 engine, numerical contracts, model-package approach and donor boundaries.

The complete study sequence present in the source directory is:

| Study | Subject |
| --- | --- |
| [00](bonsai-feasibility/00-FEASIBILITY.md) | Synthesis and dependency ladder |
| [01](bonsai-feasibility/01-GARLIC-9B-EXECUTION.md) | Garlic execution and kernel ABI |
| [02](bonsai-feasibility/02-GARLIC-9B-FORMAT-LEDGER.md) | Formats, tensors and package pipeline |
| [03](bonsai-feasibility/03-GARLIC-FORKS-COMMUNITY.md) | Forks and community evidence |
| [04](bonsai-feasibility/04-BONSAI-REFERENCE.md) | Exact Bonsai numerical contract |
| [05](bonsai-feasibility/05-TERNARY-KERNELS-GCN.md) | Ternary kernel candidates |
| [06](bonsai-feasibility/06-LINUX-MEMORY-PATH.md) | Linux memory and execution path |
| [07](bonsai-feasibility/07-THERMAL-SUSTAINED.md) | Thermal and sustained-load gates |
| [10](bonsai-feasibility/10-CAPACITY-PLATFORM-ENVELOPE.md) | Capacity/platform consolidation |
| [11](bonsai-feasibility/11-EXECUTION-PERFORMANCE.md) | Execution/performance consolidation |

There were no study 08 or 09 files in the source directory. The adjacent donor,
model-roster, platform and methodology notes are also preserved. Five small
research source/assembly artifacts remain under `bonsai-feasibility/artifacts/`;
they support historical counts and are not selected production kernels.

`snapshot-manifest.json` lists every copied source file, its original SHA256,
the public-copy SHA256 and the categories of substitutions. Original files were
not edited. Private harness/session locators were removed; local home paths and
an operator network range were replaced with portable placeholders. `BUILD_HOST`
names the operator's build machine and `192.0.2.0` is a documentation-only network
placeholder. Public source URLs, revisions, tensor identities and numerical
claims remain intact. Unavailable private local citations are explicitly marked.

No chats, harness transcripts, credentials, console serials/MACs, private
operator receipts, PDFs, model weights, SDK files or Git bundles are included.
The unreviewed `gemini-prelude.md` is excluded. Generated status/coverage exports
are omitted because their maintained counterparts already live in this repository.

See [release recovery and license boundaries](RELEASE-RECOVERY.md) for the
existing public source archives and external build/model dependencies.
