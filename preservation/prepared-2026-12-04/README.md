# Prepared model publication, 4 December 2026

Actual prepared weights are published in five separate `Bonaire-Prepared`
model repositories. The three November `Bonaire-Preview` repositories and
their immutable revisions remain unchanged: those preserve software and evidence
without model weights. New prepared artifacts contain weights and explicitly
retain `inference_supported:false` and `console_qualified:false`.

The [publication receipt](publication.json) records the exact immutable Hub
revisions, source checkpoint and staged checksums. The
[executed upload plan](upload-plan.json) preserves the native client and
licence decisions. All eight published variants came from final v4 artifacts
whose tool closure matches published engine commit
`9c667c96a9fbf13275fc22b2788da8ceb5cc6767`. Independent public restoration is
recorded separately; upload completion alone does not establish recovery.
That independent recovery is now complete: all 114 remote files across all
eight variants (24,258,550,933 bytes) were downloaded without credentials,
hashed. All eight variants passed the pinned inverse verifier: each original
GGUF size/SHA reconstructs exactly. The total includes 109 uploaded files
checked against staged SHA256/size identities and five Hub-created attributes
files checked against immutable Git blob identities, with SHA256 retained. The public C3 source archive's tree digest also matches.
[The recovery summary](public-recovery-summary.json) links the per-family
raw receipts. None of these checks executes a model or qualifies a console.

| Public family | Immutable revision |
|---|---|
| [Bonsai 2 2B](https://huggingface.co/mecattaf/Ternary-Bonsai-2-2B-Bonaire-Prepared/tree/5b553614eaf042f714d513da700b440c466b1fbf) | `5b553614eaf042f714d513da700b440c466b1fbf` |
| [Bonsai 2 9B](https://huggingface.co/mecattaf/Ternary-Bonsai-2-9B-Bonaire-Prepared/tree/5f31c08a368869c27c6bc1bf6c06a298d5658a16) | `5f31c08a368869c27c6bc1bf6c06a298d5658a16` |
| [Bonsai 2.5 27B](https://huggingface.co/mecattaf/Ternary-Bonsai-2.5-27B-Bonaire-Prepared/tree/bbc07159537906584b2612565ec026a251f627e6) | `bbc07159537906584b2612565ec026a251f627e6` |
| [Maple Preview](https://huggingface.co/mecattaf/Maple-Preview-Bonaire-Prepared/tree/7842bb588c2670dc75b6ef3ad6b22935919084a6) | `7842bb588c2670dc75b6ef3ad6b22935919084a6` |
| [Qwen3 0.6B](https://huggingface.co/mecattaf/Qwen3-0.6B-Bonaire-Prepared/tree/6e44047720c1f058fbde11bcbbc633b5e518b50c) | `6e44047720c1f058fbde11bcbbc633b5e518b50c` |

| Family | Repository | Variants | State |
|---|---|---|---|
| Bonsai 2 2B | `mecattaf/Ternary-Bonsai-2-2B-Bonaire-Prepared` | PTQ1_0, PQ2_0 | Published; inference disabled |
| Bonsai 2 9B | `mecattaf/Ternary-Bonsai-2-9B-Bonaire-Prepared` | PTQ1_0, PQ2_0 | Published; inference disabled |
| Bonsai 2.5 27B | `mecattaf/Ternary-Bonsai-2.5-27B-Bonaire-Prepared` | PTQ1_0, PQ2_0 | Published; no console fit claim |
| Maple Preview | `mecattaf/Maple-Preview-Bonaire-Prepared` | TQ1_0 with Q4_K head | Published; native full-bundle build remains blocked |
| Qwen3 0.6B | `mecattaf/Qwen3-0.6B-Bonaire-Prepared` | Q8_0 | Published; inference disabled |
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
