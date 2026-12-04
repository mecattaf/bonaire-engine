# Prepared model publication draft

Publish actual prepared weights into separate `Bonaire-Prepared` model
repositories. Leave the three November `Bonaire-Preview` repositories and
their immutable revisions unchanged: those preserve software and evidence
without model weights. New prepared artifacts contain weights and explicitly
retain `inference_supported:false` and `console_qualified:false`.

The [upload plan](upload-plan.json) is a draft. Root must select the final
payload directory, publish the converter source and fill its exact commit
before performing an upload. This audit performs no external writes.

| Family | Proposed repository | Variants | Publication condition |
|---|---|---|---|
| Bonsai 2 2B | `mecattaf/Ternary-Bonsai-2-2B-Bonaire-Prepared` | PTQ1_0, PQ2_0 | Final payloads, complete tool closure and retained NOTICE |
| Bonsai 2 9B | `mecattaf/Ternary-Bonsai-2-9B-Bonaire-Prepared` | PTQ1_0, PQ2_0 | Final payloads, complete tool closure and retained NOTICE |
| Bonsai 2.5 27B | `mecattaf/Ternary-Bonsai-2.5-27B-Bonaire-Prepared` | PTQ1_0, PQ2_0 | Same; no claim that either fits a console |
| Maple Preview | `mecattaf/Maple-Preview-Bonaire-Prepared` | TQ1_0 with Q4_K head | Download, conversion and full source reconstruction complete |
| Qwen3 0.6B | `mecattaf/Qwen3-0.6B-Bonaire-Prepared` | Q8_0 | Final payload and source pin |
| Ornith 1.5 9B | `mecattaf/Ornith-1.5-9B-Bonaire-Prepared` | Q4_K_M | **Held:** standalone licence material unresolved |

## Stage complete family folders

Use a new staging directory on NAS, keeping credentials there and all
conversion work on compute. Copy complete final variant directories from
Strix into their family folder. Do not copy an in-progress conversion, a
partial download or a rejected kernel build. Keep the variant documentation
and hashes unchanged.

Copy the corresponding [draft family card](cards/) to the staging folder as
`README.md`. Add `engine-source.json` with the exact published engine commit
and the complete critical tool-source hashes reported by every variant's
receipt. The family card refers to that file rather than a mutable branch.

Generate a root `checksums.json` containing the size and SHA256 of every
staged regular file except itself. Include all variant payloads, manifests,
verification receipts, model licences/notices, source-card provenance and the
family documentation. Reject symlinks or undeclared files before upload.
Re-run `packages/prepare_weights.py verify` against each variant using the
published converter revision on compute.

The precise source licence texts and notices are retained under
[licenses](licenses/), with immutable URLs and hashes in
[license-provenance.json](license-provenance.json). Bonsai's upstream
`NOTICE.txt` must accompany its Apache licence. Maple's GGUF repository links
the base model's MIT licence; preserve that exact linked source. Ornith's
model cards declare MIT, but both linked standalone licence locations were
unavailable during the check. Preserve that evidence and keep its weight
upload held rather than fabricating a licence document.

## Use the existing native uploader

The installed `hf` CLI uses `huggingface_hub 1.10.2`. Its `upload` command
creates an absent repository and uploads a complete folder using
`HfApi.upload_folder`, which calls `create_commit` once in this version.
[Installed-source identities](native-client.json) fix the inspected code.
Current online `main` documentation describes newer adaptive batching;
do not transfer that behavior to this pinned client.

Check `hf --version` and `hf auth whoami` on NAS. The authenticated identity
must be `mecattaf`. No token is copied to compute or placed in command-line
arguments. For a completed family folder, the native command is:

```sh
hf upload mecattaf/Ternary-Bonsai-2-2B-Bonaire-Prepared \
  /tmp/bonaire-publication-dec04/bonsai-2b . \
  --repo-type model --no-private \
  --commit-message 'Publish exact reversible Bonaire prepared weights; inference disabled'
```

The exact arguments for the other families are in the upload plan. Do not
use `--every`, `--delete` or a background uploader. A new prepared repository
does not need to modify an earlier preview.

## Record publication and restoration separately

Save the returned immutable Hub commit SHA. Inspect the complete remote
file listing, card readiness fields, byte counts and advertised LFS/Xet
SHA256 values at that revision. Compare them with the staged checksums.

Independently download and hash the exact revision on compute. Record which
files were actually downloaded. Upload success and agreement with remote
metadata are separate from a complete re-download and do not establish
inference correctness or original-console qualification. A publication
receipt must state the validation scope it actually completed.
