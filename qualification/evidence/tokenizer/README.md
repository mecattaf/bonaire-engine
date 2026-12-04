# Exact Bonsai tokenizer component and CPU frontend evidence

This qualification covers vocabulary-only text encoding, byte decoding and
the full native common Jinja path. It executes no model layers, sampler or
server and opens no GPU backend. All inference/console qualification fields
remain false. Tools, image/video input and prompt-part input-origin tracking
are outside these fixtures.

The external component at `actual-assets-v3` contains a zero-tensor native
GGUF and the exact published Jinja text. Its `tokenizer.gguf` is 10941280 bytes,
SHA256 `9a23afdee6c3df28b4209f00471caa7420c542d7dbd87f1e0e93dbe27cfbb213`.
All tokenizer records are copied verbatim from the actual 2B/9B archived
headers, including all 248320 rows/types, 247587 merges and the source-specific
BOS/EOS policy. Both checkpoints' exact licences, notices and model cards are
attached in separate source-document directories. No neural weight is copied.
The committed `asset-manifest.json` records those bytes and source identities;
the actual component stays outside Git.

## Compatibility findings

- The pinned upstream `models/ggml-vocab-qwen35.gguf` has 151936 tokens and a
 327-character template. It is rejected for these models despite its name.
 `rejected-upstream-vocabulary.json` preserves the measured mismatch.
- The pinned HF base JSON has 248044 regular BPE entries and 26 added IDs;
  its strings/merges match the corresponding GGUF entries, but 250 GGUF rows
  are absent. Its raw added-token policy is not the complete GGUF policy.
  `base-HF-array-comparison.json` and source pins preserve that boundary.
- The base 2B template defaults thinking off; the actual Bonsai 2B template
  defaults thinking on and matches the base 9B template byte for byte.
  The exact GGUF template SHA is
  `a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715`.
- The HF JSON performs NFC normalization. Pinned Prism 43 qwen35 BPE passes
  original text to its Unicode regex/byte encoder. The initial HF-NFC run
  fails 15 of 108 checks on decomposed accents and resulting chat token IDs;
  its protocol, source snapshots, expected results and native outputs remain
  under `failure-v1/`. All Jinja-rendered bytes matched in that failed run.

The final reference therefore names a distinct **GGUF/Prism byte-preserving
contract**. Rust-tokenizers is configured through its native API with no
normalizer and actual GGUF control/user-defined added-token metadata. The
original HF assets remain untouched. This is not unmodified HF-pipeline
compatibility. The reference binds every regular BPE entry, all merges and
248077 active text-encoding IDs; 243 unused GGUF rows are excluded from that
Rust encoding reference.

## Qualification

`protocol.json` freezes the exact sources, binaries, assets, independent
expected results and exact-match criteria before native qualification.
`native/receipt.json` checks 108 cases across the exact component, original 2B
and original 9B: 25 token fixtures, 8 text-only chat fixtures, native CLI probes,
complete-result identity and CPU/vocabulary-only/no-mapping admission.
The corpus includes whitespace, contractions, Japanese, combining marks,
Hindi/Thai, emoji, NUL, special parsing on/off, thinking default/on/off and
invalid message rejection. Decoded byte pieces must concatenate to the exact
original UTF8 input. Native Jinja-rendered bytes and token IDs must match the
independent Jinja2/Rust expectations exactly.

Five controls reject an unconfigured base tokenizer, a missing regular BPE
entry, a regex without combining marks, unexpected NFC and the wrong base 2B
thinking default. The native source files are rehashed before use. Native
helper, CLI and dependency identities bind the clean pinned source; runtime
SONAME targets must resolve to those hashed libraries. Source/helper/template
identities are cross-checked inside the metadata too.

The independent review under `independent/` additionally compares all 248320
native token texts, attributes, byte pieces and EOG flags between the exact
original 2B and the component, in two bounded batches. Unused rows have empty
pieces. The observed EOG set is 248044, 248046, 248063, 248064, 248065. This does
not establish encoding coverage for unused IDs or an application stop policy.

The upstream code pin is PrismML-Eng/llama.cpp
`43f31f400c66dd44ce52a044119db77c271fed06`. `native-build.json` records the
CPU-only Clang 21.1.8 build with generic x86-64 flags and GPU backends disabled.
The native tokenizer CLI already supports vocabulary-only loading; the tiny
C++ fixture exposes the `enable_thinking` field missing from the upstream
test-template CLI's common-path options. It calls the existing full common
Jinja API and creates no inference context. This is a lab build rather than
a PS4 host-binary release.

## Reproduce

Run substantial work on the declared compute host through the runtime
isolation wrapper. Inputs below are exact v4 source headers and their pinned
inventories, with each source's previously captured document directory:

```sh
python3 references/tokenizer_asset_tests.py
python3 references/tokenizer_assets.py \
  --source packages/inventories/bonsai-2b-ptq.json /path/to/2b/source.header.bin \
  --source packages/inventories/bonsai-9b.json /path/to/9b/source.header.bin \
  --documents /path/to/2b/source-documents \
  --documents /path/to/9b/source-documents --output /tmp/new-tokenizer-assets
```

Build the unmodified pinned source using the exact CMake options in
`native-build.json`, then build targets `llama-tokenize` and
`test-chat-template`. Compile `references/tokenizer_native_fixture.cpp`
against that build's `llama-common`, `llama`, `ggml` and `ggml-base` libraries;
the source uses the public vocabulary API and existing common chat API.
Independent expectations use Rust-tokenizers 0.23.2 and Jinja2 3.1.6.
`references/tokenizer_reference.py` freezes those expectations from the
actual GGUF header before `references/tokenizer_check.py` runs the 108 checks.

The existing runnable assembler still expects its own pinned tokenizer
artifact contract. Do not relabel this GGUF as `tokenizer.json` or fill a
blocked recipe's hash with it. An explicit format/loader integration and
complete graph/provider/numerical evidence remain required.
