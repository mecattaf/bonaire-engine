# Bonaire engine implementation

## Overnight scope confirmed by Tom on 5 December 2026

Garlic capability parity is the target, including its Qwen3.5-9B MTP path.
MTP was an implementation gap, not an operator scoping omission. The separate
published-precision Bonsai 2.5 / Qwen3.8-derived 27B target remains in scope;
do not infer its graph or memory layout from Garlic's 9B control.

Tom authorized one additional hour with parallel subagents while unsupervised.
Keep the live PS4 idle after its thermal cutoff. Its placement stays fixed,
factory fan target remains 80 C, and no fan/clock/boot setting may be changed.
Do not renew a governor to evade the recorded cooldown latch. Build and test
on Strix, preserve actual limits and publish source/build evidence as mecattaf.
Source preparation or CPU tests must never be reported as measured MTP speed
or a working 27B console runtime.

## Current direction from Tom on 4 December 2026

The target is the original 2013 PS4 only. Do not spend this session on PS4
Slim or PS4 Pro qualification. Keep CUH, board/southbridge, firmware and
power-label differences explicit, including Japanese and US units.

Tom now wants the standalone Bonaire runtime and model packages to move
closer to Gufo's extension system, and wants Gufo's community automation and
contribution lessons reused. This supersedes the earlier prohibition on
extension-system design below; it does not by itself require Gufo's large
machine host, C++ ABI or scheduling runtime. Prefer existing contracts and
native tool features over another framework.

The authorized work includes further model conversion/preparation, an exact
two-phase arrival plan (A: TV-attached setup until safe closet placement on
Ethernet through BE550 to NAS; B: genuinely headless operation), and a
Codex-supervised test sequence including fan and thermal checks. No console
is currently connected. Preparation and simulated checks must not be reported
as hardware results. A closeable door is not proof of adequate cooling.

Keep the published-codec/scale-bit preservation rules, FP16 KV, FP32 state,
16K validation floor and existing readiness gates. Preparation artifacts may
be emitted with an explicit unqualified state; missing graph or device proof
must never be converted into an inference-ready claim.

The project CLI remains disabled. Root integrates shared-checkout changes;
agents own disjoint paths and must coordinate before changing contracts.

Portable implementation contract: this file, STATUS.md and ADAPTATION-COVERAGE.md. The original 2026-11-27 brief is archived at docs/research/handoff-afternoon.md; later user decisions recorded here supersede it. No private journal path is needed to recover the project. Primary donor: Garlic upstream e8263d9. Fork 0dbdb78 supplies archived Orbis reference instrumentation and GRW1.

Latest user correction supersedes the brief's Gufo-host/extension direction: Gufo is reference only, designed for more powerful AMD machines. Build standalone Garlic-equivalent inference on Bonaire/Linux, bypassing Orbis. Do not require Gufo's server, plugin API, provider registration, C++ ABI or scheduling framework. Selectively learn cache/lifetime/cancellation ideas; package/runtime contracts belong to Bonaire. Existing Orbis reference artifacts are archived comparison tools, not runtime dependencies.

Tom's current-session instructions: do not use the project CLI. GitHub CLI actions must use account mecattaf; verify with `gh api user --jq .login`. Tom resolved D1 by authorizing public mecattaf/bonaire-engine. Push source, tests, documentation and qualification receipts at stopping points. Attach build drops as release assets; model weights belong outside Git.

Use dependency gates, no duration estimates in docs or reports. No console contact, boot or kernel changes, no model split across consoles, no 32K. Preserve the published model precision, FP16 KV, FP32 state and 16K floor. Control preserves Garlic numerics unchanged. Console gates remain unverified until operator evidence.

Tom's added direction: produce precompiled, ready-to-load PS4/Bonaire model packages for Hugging Face. He explicitly authorizes publishing imperfect/incomplete work now for preservation. Three preparation previews are published with contains_weights:false and inference_supported:false; see preservation/catalog.json and docs/PACKAGES.md. No complete packed model has been emitted. Publishing a research snapshot does not waive runnable-package or PS4 gates. Preserve each published tensor's codec, logical values and scale bits through verified reversible packing. The 27B is Qwen3.8-derived but GGUF qwen35; do not assume Garlic 9B graph equivalence.

All compilation and substantial tests run on strix-coordinator through fleet-exec, with staged non-secret inputs. Before every nix build check df -h /nix there: require 25 GB free. No builds on NAS or strix-worker. Never submit hand-built PM4 to Strix, restart Gufo, Herdr, or the user manager. Runtime-sensitive tests must use ~/.local/bin/runtime-test on the execution host. No live runtime cleanup. No weights or credentials committed.

Shared checkout: /tmp/bonaire-engine. Agents own disjoint paths. Do not commit while other agents are working unless instructed by root. Root integrates and commits. Build directories: use lane-specific /tmp paths on Strix, never overwrite another lane checkout. Report exact commands and raw gate evidence; use harvested/builds/parity/benched/verified with lab/console provenance.

Document donor revision, license, purpose and unverified boundaries. The public source remote is https://github.com/mecattaf/bonaire-engine. Existing journal bundles remain recovery copies. Hugging Face CLI is authenticated as mecattaf with model-repository write permission. Publish incomplete work with its actual limitations; reserve runnable/PS4-verified claims for passing gates. Never commit credentials or copy them to compute. Never touch /tmp/ps4-dummy-dotfiles or transcript files.
