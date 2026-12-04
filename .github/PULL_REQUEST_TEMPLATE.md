## Change and scope

Describe the concrete behavior or model variant added, its original-2013-PS4
scope, and the remaining graph/runtime blockers. For interface changes,
distinguish a proposed source API from any exact native host/build ABI.

## Immutable inputs

- Provider/preparation repository, source commit and clean-tree digest:
- Published variant/codec, weight repository, revision and filename:
- Whole-file byte count/SHA256; publisher hash versus local verification:
- Source and weight licenses, with separate provenance links:
- Recipe and preparation receipt paths/SHA256; payload and manifest identities:

Use `N/A` for unrelated changes. For extensions, keep implementation and
catalogue binding in separate commits; regenerate the index. Leave incomplete
recipe/receipt fields null.

## Evidence

Give exact commands, execution host/tool versions, source/artifact identities,
results, independent references and negative controls. Include failed cases
and explicit skips. Record current-catalogue `check` and `--root ...
verify-source` results where applicable.

State the achieved scope: metadata review, reversible preparation, numerical
fixture, or identified-device evidence. Prepared weights do not establish a
runnable model; v1 inference/console flags remain false.

## Physical follow-up

List any dependency gates and proposed manual run card. Publish sanitized
CUH/firmware/kernel/software evidence only; keep serial numbers, MAC/IP
addresses, keys and credentials private. Include settings only when measured.
Hosted CPU/fork checks authorize no
console execution, publishing token use or automatic retry/reset.

See CONTRIBUTING.md at the repository root for the source-binding workflow
and review boundaries.
