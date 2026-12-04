# Exact shared Bonsai text component

[Public immutable component](https://huggingface.co/mecattaf/Bonaire-Bonsai-Text-Components/tree/42843729bed2c9f4f1ef40260a61de0639be3817)
contains the zero-tensor GGUF and exact shared 2B/9B template, with source,
licences and frontend evidence. It contains no neural weights or serving
runtime. Inference and console qualification remain false.

[The publication record](publication.json) binds source 37cf2a7, the root
checksums and [independent public recovery](public-recovery.json): all 81
remote files, 11,927,524 bytes and 311 identity/scope checks pass. Recovery
checks did not rerun the semantic harness. The source-bound native evidence
is [tracked separately](../../qualification/evidence/tokenizer/README.md).

Coverage is 25 text and eight text-chat fixtures, 108 native comparisons and
all 248,320 lookup IDs. The 243 unused rows have lookup/piece evidence only.
GGUF/Prism preserves UTF8 bytes; the base HF JSON's NFC behavior differs.
The original incompatible run and negative controls are preserved. Apache
tokenizer/template data, GPL Bonaire source and MIT native dependency licences
remain separate. No ready-model contract is established by this component.
