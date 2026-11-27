# Release recovery and license boundaries

Audit date: 27 November 2026. This records observed source/artifact coverage and
specific remaining distribution inputs. It does not declare PS4 qualification.

The public [initial lab release](https://github.com/mecattaf/bonaire-engine/releases/tag/lab-preview-2026-11-27)
contains the Linux diagnostic archive, both Orbis instrumentation packages,
diagnostic kernel bytes, build/verification receipts and SHA256SUMS. The Linux
archive includes its exact engine source snapshot at
`fe7dd9d9be5ee8cb642c9e82569d384546887b24`; that binary revision is distinct from
the later release documentation/history revision.

The same release includes
`garlic-corresponding-source-d6fbb0ee57d5.tar.gz`, SHA256
`d6fbb0ee57d5affdacbb01d6206b552c061d8f9db31ece7f5fda4e6240fe1e7d`.
It preserves the pristine tracked Garlic fork, a complete Git bundle at
`0dbdb782c57c2e686d8e2320cbd1dc78231a48ee`, both ordered instrumentation patch
series, the build recipe and notices, and secondary diagnostic source/code.
It includes no model weights or SDK. The public repository preserves the
implementation, tests, numerical failures and passing receipts. This research
snapshot fills the previously missing planning-document context.

## Orbis build dependency recovery

The SDK is OpenOrbis v0.5.4 `toolchain-llvm-18.tar.gz`, 158,688,666 bytes,
SHA256 `3c7cd5bb593ca74fa1c13fd59f3938dc0fc07985167f7275063019e63abe4526`.
Its [official release download](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/releases/download/v0.5.4/toolchain-llvm-18.tar.gz)
and [source at the release tag](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/tree/v0.5.4)
are external dependencies. The SDK's root
[LICENSE](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/v0.5.4/LICENSE)
is GPLv3; individual bundled components retain their notices. Do not describe
the whole SDK as MIT or replace it with Sony's proprietary SDK.

The exact downloaded SDK is preserved on the development build host and is
recoverable by the pinned URL/hash; it is not mirrored in the current release.
Consequently the source is reviewable without that SDK, but a fully offline
Orbis rebuild requires separately preserving the SDK and its dependency/source
notices. This is an external build-input boundary, not a missing Garlic patch.

The [Orbis recipe](../../orbis/garlic-instr/README.md),
[SDK receipt](../../orbis/garlic-instr/evidence/sdk-source.json) and matching
build receipts pin Clang 21.1.8, linker identity and the Nix/OpenSSL 1.1.1w
PkgTool runtime. OpenSSL is a host packaging-tool dependency and is not shipped
as console code. Nix store paths in receipts identify the actual build inputs;
the pinned Nix sources/recipe are needed to recover those paths elsewhere.

## Garlic control weights

The pinned [Garlic model card](https://huggingface.co/garlic-llm/garlic-llm-ps4/blob/b822be026e37053bf2000ff31a759028e650f59b/README.md)
labels the all-in-one package as mixed-license. Its source code is GPLv3;
its Qwen3.5-9B weights are Apache-2.0, Chatterbox weights MIT, and Parakeet
weights CC-BY-4.0. The upstream
[Qwen license](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/LICENSE)
independently supplies the Apache-2.0 text. Code licensing is not a substitute
for model licensing.

The current instrumentation packages contain no control weights. The exact
trunk and MTP files remain separate, with hashes and extraction provenance in
the [weight receipt](../../orbis/garlic-instr/evidence/weights-receipt.json).
They are Garlic's converted/requantized control artifacts; they are not an
unchanged published Bonsai package. Operators may recover them from the pinned
`Garlic-LLM-1.19.pkg` using the documented verifier.

Before mirroring the extracted control weights, include the exact Qwen license,
applicable attribution/NOTICE material and a conversion/provenance notice in
that payload. Before mirroring the complete mixed package, retain the separate
Chatterbox/Parakeet terms and credits too. Those complete model-specific notice
payloads are not supplied by this research snapshot. The existing code/source
preview does not itself supply those model-specific licensing files.

## Published-model previews

Each Hugging Face preview needs its own unchanged-weight provenance and
model-specific license/NOTICE, even when it shares this GPL engine or the same
`qwen35` graph family. Preserve the source/archive link, runtime/package ABI,
layout/kernel/descriptor/tokenizer/template hashes, fixtures and the actual
candidate evidence state. Public imperfect previews may disclose missing
operators or tests; a PS4-verified label requires the unit's returned evidence.
No credentials or publication authorization tokens belong in those payloads.
