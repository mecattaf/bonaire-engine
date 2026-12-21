# What Pack of Pups stores in Engram

**Engram speaks in short sequences of exact token IDs.** In this checkpoint the current token and its two predecessors determine which learned rows to read. A longer context affects how the model uses those rows. This distinction lets an engine fetch the right data early without predicting what the model will think.

Consider the last word of **fishing near the bank** and **cash near the bank**. Both end in IDs 3043, 279, 5883. Both fetched exactly the same 16 rows and the same 2,048 numbers for *bank*. Each sentence can still yield a different result because the running model controls how strongly the retrieved values enter its four residual streams.

## A direct tokenizer and table experiment

The [Strix study](../qualification/evidence/2026-12-21/loyal/dialect/study.json) used the original v2 tokenizer with no additional chat wrapper. Each side started with empty history. It authenticated every page used by the examples, decoded the published trits and scale, and compared the two vectors at the final token **before** the learned projections and gates. A cosine of 1 means the vectors point in the same direction. Near zero describes their geometry at this point only. These numbers do not score semantic similarity or model quality.

| Text A | Text B | Same pair rows / 8 | Same triple rows / 8 | Cosine |
|---|---|---:|---:|---:|
| fishing near the bank | cash near the bank | 8 | 8 | 1.000 |
| near the bank | to the bank | 8 | 0 | 0.484 |
| near the bank | near a bank | 0 | 0 | 0.062 |
| blue house | blue home | 0 | 0 | −0.001 |
| `return x` | `return  x` (two spaces) | 0 | 0 | 0.007 |
| `bank` | a space then `bank` | 0 | 0 | −0.043 |
| café (composed) | café (combining accent) | 0 | 0 | 0.004 |

For example, the two code samples end in the same ID 830. The second sample inserts ID 220, changing both lookups. The [original Engram paper](https://arxiv.org/html/2601.07372v1) and [DeepSeek demo](https://github.com/deepseek-ai/Engram/blob/main/engram_demo_v1.py) describe canonicalization including lowercasing. The [Loyal tokenizer](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) has a null normalizer. Preserve case, accents, punctuation, whitespace and template boundaries exactly. Even identical-looking text may yield different token IDs.

## What selects a row

The [pinned Transformers implementation](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L788-L901) and [native reader](../engines/loyal/storage/records.c) map one unpadded sequence as follows. Here `t` is the current ID, `p` the previous and `q` the one before it. The caret is integer XOR.

```text
pair   = (t × 23703573157769) ^ (p × 20109073645365)
triple = pair ^ (q × 8052911324071)
row[h] = offset[h] + (mix[h] mod size[h])
```

Heads 0–7 use the pair. Heads 8–15 use the triple. All sixteen use distinct prime table sizes from 10,000,019 to 10,000,339. Offsets are the cumulative preceding sizes. These sixteen mappings share just two mixed integers. We read the exact multipliers, sizes and offsets from the checkpoint. They are listed in the receipt. Each head contributes 128 values. All sixteen are used even though the separate expert router selects only eight experts per layer.

The history starts with two copies of 248044. The token `<|endoftext|>` (248044) uses the preceding history itself, then resets the next token's two predecessors. `<|im_end|>` (248046) also ends generation, but in a supplied multi-turn prompt it does **not** reset this lookup. Appending `bank` after the former reproduced standalone `bank` on all sixteen heads. After the latter it matched none. These statements describe lexical addresses only. Attention, convolution and recurrent state have separate lifetimes.

## What a row carries

We verified all 128 original lookup shards against the pinned checksum manifest. The [publisher's unpacker](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py#L68-L76) stores five base-3 digits per byte, lowest first. A digit minus one gives −1, 0 or +1. A separate little-endian FP16 scale applies to each entire 128-value row. The [lookup decoder](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py#L98-L105) multiplies by the scale with its floor and rounds to BF16. The routed experts have a different format with extra ratio bits.

* The 160,003,584 stored rows include 498 padding rows. Counting all 20,480,458,752 logical trits, excluding one unused digit per shard, gave **27.294% negative, 45.591% zero and 27.115% positive**. Including row padding, the code stream occupies 4,096,091,776 bytes and scales occupy 320,007,168 bytes. We found 2,554 distinct scale bit patterns, all positive and finite.
* One token selects 2,048 trits and sixteen scales. At the file's packing density that averages **441.6 bytes** of encoded content. Actual row boundaries can straddle code bytes. Bonaire's [lossless packets](../engines/loyal/storage/records.c) use 512 bytes total including phase and padding. Cold requests can consume sixteen separate 4 KiB pages, or **65,536 bytes**. These are storage and transfer quantities. They cannot establish a capacity in facts or independent bits of knowledge.
* [The layer](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L905-L985) sits before attention in block two. Its learned key projection produces four keys, its value projection one shared value. Normalized stream state controls each gate. A four-tap depthwise convolution uses lags 0, 3, 6 and 9. The [native graph](../engines/loyal/pups/graph.h) retains this contextual computation. A shared table can supply identical raw rows to separate workers while each worker keeps its own state.

## Repetition versus a collision

Two occurrences of the same pair intentionally reuse the first eight rows. A collision means distinct input sequences select the same address within one head. With the history fixed to `near the`, we swept the 248,077 registered tokenizer IDs, including special tokens. Per head, subtracting distinct addresses from IDs gave 2,674–3,415 excess mappings. The most crowded single row held four IDs. The full set of addresses was unique in this fixed-history sweep. The mixed integers were distinct, and the product of any three of these prime moduli exceeds the mixed integer range. Different mixed integers cannot share all eight residues. This says nothing about distinct histories yielding the same mixed integer.

In equal windows of 2,327 actual tokens from this repository's C source and the model's English license, we counted one and two excess single-head mappings respectively, and zero complete signature collisions. The code used 1,142 distinct pairs and 1,587 triples. The license used 1,478 and 1,924. Replaying the 64-token prompt chunks and 8,192-entry row cache gave **23,580 versus 29,287 page requests**, 19.5% fewer for this particular code sample. Different documents can reverse that ordering. Replaying the four actual roles independently reproduced all four [native page-byte totals](../qualification/evidence/2026-12-21/loyal/native/final.json), 46,637,056 bytes in aggregate.

The practical opportunity is exact prefetch for known tokens. Compute the next prompt chunk's addresses while the current chunk runs. Preserve both predecessor IDs at chunk boundaries. For generated text, wait for the next selected ID. Never reuse a contextual output solely because a row matches. None of these measurements requires changing the checkpoint.

## Reproduction on compute

Use the original v2 `source/`, prepared `pages/`, NumPy and tokenizers 0.22.2. The corpus receipt records relative file names and SHA-256 for the newline-joined text. The files used here match engine revision `b7eb3d6`. Run from the isolated compute checkout with the same corpus. The script reads all lookup shards but emits only statistics, IDs and example comparisons.

```sh
/home/tom/.local/bin/runtime-test -- env OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false \
  python3 -B -m references.loyal_dialect "$PUPS"
/home/tom/.local/bin/runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_dialect.py -v
```

This is a local Strix study with no PS4 workload. The [model card](https://huggingface.co/LoyalAI/Pack-of-Pups) describes the released checkpoint. The reference formulas follow the Apache-2.0 LoyalAI and Transformers sources linked above.
