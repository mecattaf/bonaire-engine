# Independent vocabulary and normalization review

4 December 2026. CPU vocabulary-only checks on Strix through `runtime-test`.
No inference context, tensor evaluation, GPU execution, console test or ready
provider claim. The component remains prepared and `inference_supported:false`.

Final review is closed with no remaining blocking issue against protocol
`647edaba5f52b65652a24840c6a43bb8ae61203c3b10e62529995a1fcc2f47ec`,
expected results `c74fcc99a96b95c6323864af7aa5da95341e16b72b9cdcb84cc4ac371b02c736`,
and native receipt `b7d6958f37a6c5fd2e9c0cd39fb5a8a5f4c7da7d0392949ee5429d21abc805e6`.
The exact final receipt was checked on Strix at
`/tmp/bonaire-tokenizer-dec04/native-run-v5/receipt.json`: all 108 cases and
the five explicitly named negative controls pass. Five asset tests also pass.

Review findings were addressed before that freeze: source-header verification
scope is explicit; the license flag requires nonempty pinned material for
every source; the reference binds the complete regular vocabulary rather
than a subset; nested source/parser/reference/template identities are checked;
and loader-facing SONAME targets must resolve to hashed CPU build libraries.
The failed HF-NFC run is preserved. These changes do not alter tokenizer
record bytes, native helper bytes, C3 conversion or existing readiness gates.

The two verbatim protocols and aggregate receipts here use the frozen native
helper source `e80fe700086f61f2265316645cb5b07294e9911f8dcb097cbca92984968814c6`
and binary `99c43bfeacb51294be2607ffe9d2e3cedef2072df159dc7fb7b7446a08727dc8`.
Each receipt records its protocol and input hashes. Original large native
outputs remain under `/tmp/bonaire-tokenizer-review-dec04-v2` on Strix; they
are reproducible with the recorded ID batches and are not added to Git.

## Every ID lookup

`tokenizer-all-rows-review.py` checked all **248,320** IDs in two bounded
input batches, against both the original 2B GGUF and the zero-tensor component.
Both native results were byte-identical. An independent GGUF metadata reader
then checked each ID's token text and exact attribute bits. Expected normal
token pieces came from a separate GPT-2 byte-alphabet inverse, control and
user-defined pieces from their UTF-8 strings, and unused pieces from the
pinned native unsupported-type suppression rule. No tokenizer-library decode
routine provided these expected bytes. There were zero mismatches.

The original 2B whole-file SHA was independently checked as
`36061ad406df8a4903a6db005be350c50fabfaf717f9ef0acf4b76adcd9929fa`;
the component SHA was
`9a23afdee6c3df28b4209f00471caa7420c542d7dbd87f1e0e93dbe27cfbb213`.
The protocol verified every recorded native dependency before and after the
run. This lookup check used `actual-assets-v3`; later manifest-only changes
do not change these specifically identified tokenizer bytes.

| GGUF type | Rows | Observed native piece behavior |
|---|---:|---|
| Normal | 248044 | GPT-2 byte-alphabet decode |
| Control | 27 | Literal special-token bytes when pieces are requested |
| User-defined | 6 | Literal token bytes |
| Unused | 243 | Empty piece; token text and unused attribute still retained |

The complete native EOG set matched in all four runs:

| ID | Text |
|---:|---|
| 248044 | `<\|endoftext\|>` |
| 248046 | `<\|im_end\|>` |
| 248063 | `<\|fim_pad\|>` |
| 248064 | `<\|repo_name\|>` |
| 248065 | `<\|file_sep\|>` |

This establishes lookup, metadata, piece and EOG parity for all IDs. It does
**not** establish text-encoding coverage for every ID. In particular, the 243
unused rows remain outside the independent Rust reference's active encoder
vocabulary. Do not register them as added tokens or silently change their
type to manufacture encoding coverage.

## Normalization seam

`tokenizer-normalization-review.py` independently tested UTF-8 bytes
`65cc8120c3a9` (decomposed accented e, space, composed accented e). The native
component and a Rust BPE configuration with no NFC step both produced IDs
`[68, 52033, 3825]` and preserved the original bytes. The unmodified HF JSON's
NFC pipeline instead produced `[933, 3825]` and was rejected as that reference.
Only the normalizer was changed in this plain-text seam; no special-token
case depends on that additional probe.

Pinned Prism qwen35 selects its combining-mark-aware regex, passes the raw
text to `unicode_regex_split`, and reconstructs words from the original
codepoints before byte encoding. It does not call NFC on this BPE path.
Thus the qualified reference configuration must be described as the
GGUF/Prism contract, with explicit GGUF added-token policy and no NFC;
it is not unmodified HF tokenizer-pipeline compatibility.
[BPE path](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-vocab.cpp#L645),
[Unicode split](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/unicode.cpp#L1484)

## Scope and reproducibility

The separate author's finite corpus covers 25 text-token fixtures and eight
text-only chat fixtures. Tools, multimodal payloads, arbitrary text, invalid
UTF-8, and a separate automatic BOS/EOS-insertion path are not established
by this independent lookup protocol. Control-token strings do not qualify
audio or tool execution. The pinned common chat API defaults thinking to
true, matching the retained GGUF template's intended default; an HF base2B
template with default thinking off is a different contract.
[Common chat defaults](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/common/chat.h#L258)

The all-ID protocol parses the zero-tensor component and uses the pinned
native fixture with `vocab_only=true`, load mode none, and no context. Pinned
source returns before tensor loading for that mode. The CPU build disables
dynamic backend loading and registers only its CPU backend. `/proc/maps`
checks are supplemental evidence; absence of a file mapping alone would not
prove that a different program had skipped weight reads.
[Native vocab-only return](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama.cpp#L364)

Reproduce on Strix with the recorded native build, component, original model
and immutable dependency identities staged at the original explicit paths.
Use the on-target runtime wrapper and the Nix Python environment
`/nix/store/2c1yz16gil6lmnif5kfxs3jhc37hkx58-python3-3.14.7-env/bin/python3`.
Choose a new private directory: the protocols refuse existing native outputs.
The aggregate all-ID receipt is preserved here as
`tokenizer-all-rows-review.json` (the protocol writes `all-rows-review.json`);
the normalization receipt is `tokenizer-normalization-review.json`.
