# Bonaire engine implementation

Authoritative brief: /home/tom/today/ps4/handoff-afternoon.md, final 2026-11-27. Read it before working. It supersedes earlier planning documents. Primary donor: Garlic upstream e8263d9. Fork 0dbdb78 supplies Orbis headless instrumentation and GRW1.

Latest user correction supersedes the brief's Gufo-host/extension direction: Gufo is reference only, designed for more powerful AMD machines. Build standalone Garlic-equivalent inference on Bonaire/Linux, bypassing Orbis. Do not require Gufo's server, plugin API, provider registration, C++ ABI or scheduling framework. Selectively learn cache/lifetime/cancellation ideas; package/runtime contracts belong to Bonaire. Existing Orbis reference artifacts are archived comparison tools, not runtime dependencies.

Tom's current-session instructions: do not use the project CLI. GitHub CLI actions must use account mecattaf; verify with `gh api user --jq .login`. The account preference does not authorize creating a GitHub repo; D1's local-bundle fallback remains in force.

Use dependency gates, no duration estimates in docs or reports. No console contact, boot or kernel changes, no model split across consoles, no 32K. Preserve the published model precision, FP16 KV, FP32 state and 16K floor. Control preserves Garlic numerics unchanged. Console gates remain unverified until operator evidence.

Tom's added direction: produce precompiled, ready-to-load PS4/Bonaire model packages for eventual Hugging Face publication. Preserve each published tensor's codec, logical values and scale bits through verified reversible packing; frontload compilation, graph/layout preparation and independent numerical proofs. Candidate and PS4-verified releases require distinct evidence. No model package has been published. See ADAPTATION-COVERAGE.md for the complete donor/seam/proof map. The 27B is described as Qwen3.8-derived while its GGUF architecture is qwen35; do not assume Garlic 9B graph equivalence.

All compilation and substantial tests run on strix-coordinator through fleet-exec, with staged non-secret inputs. Before every nix build check df -h /nix there: require 25 GB free. No builds on NAS or strix-worker. Never submit hand-built PM4 to Strix, restart Gufo, Herdr, or the user manager. Runtime-sensitive tests must use ~/.local/bin/runtime-test on the execution host. No live runtime cleanup. No weights or credentials committed.

Shared checkout: /tmp/bonaire-engine. Agents own disjoint paths. Do not commit while other agents are working unless instructed by root. Root integrates and commits. Build directories: use lane-specific /tmp paths on Strix, never overwrite another lane checkout. Report exact commands and raw gate evidence; use harvested/builds/parity/benched/verified with lab/console provenance.

Document donor revision, license, purpose and unverified boundaries. Bundle at stopping points under /home/tom/today/ps4/bundles until the owner creates a GitHub repo. Never touch /tmp/ps4-dummy-dotfiles or transcript files.
