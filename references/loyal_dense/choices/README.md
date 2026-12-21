# Loyal 6GB and CHiPS on twelve engineering questions

This is a fixed first-token diagnostic for the [original](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693) and [same-size CHiPS](https://huggingface.co/Kujirachan/Loyal-6GB-CHiPS-Abliterated-GGUF/tree/e2f80708564863b636f2a32a1fa4366af178db2f) 27B models. It excludes the separate Q8 edits. Each complete 6,163,839,520-byte file passed its pinned SHA-256 check before use. The [Strix receipt](../../../qualification/evidence/2026-12-21/loyal/dense-choices/paired.json) includes the hashes, prompt token IDs, answer token IDs, logits, full-vocabulary winners and rankings.

## Conditions

The [driver](run.py) takes the user text directly from [the twelve original questions](../../loyal_choices.py) with lane 0 and rotation 0. The correct position cycles through D, A, B and C three times. It applies the dense GGUF template for one user turn with no tools, thinking disabled and a generation prompt. The embedded template ends the assistant prefix with `<think>\n\n</think>\n\n`. The user instructions and option order are identical across the two runs. The dense and Pups chat wrappers differ.

Each question starts a fresh Strix process. The [fixed prompt probe](first.cpp) uses the [accelerated Jaguar CPU path](../../../engines/loyal/jaguar/README.md), 64-token chunks, six threads, 16K context allocation, FP16 KV and the donor's FP32 recurrent state. It validates that the four letters each encode to one token and checks all 248,320 logits for finiteness. Lower token IDs break exact ties.

* **Greedy** scores only an exact single uppercase letter chosen over the entire vocabulary. Whitespace, explanations and other tokens count as wrong.
* **Constrained** ranks the four literal letter logits from that same forward pass. It generates no follow-up tokens. A forced choice can hide a formatting failure.

## Paired results

Both models chose the same letter on all twelve prompts. Both scored **5/12 greedy and 5/12 constrained**, with 12/12 valid letters. Even the top two choices are identical on every item. The only change in ranking is the swap of third and fourth on `tail`. The two variants made the same seven errors, so selecting between their first answers cannot improve this sample.

Each model saw 1,089 prompt tokens in total. The first letter in each ranking is also the full-vocabulary winner. Gap is the difference between first and second letter logits within a row. These differences are uncalibrated.

| Question | Correct | Original ranking | CHiPS ranking | Original gap | CHiPS gap |
|---|:---:|:---:|:---:|---:|---:|
| bank | D | DABC | DABC | 0.0464 | 0.0733 |
| kv | A | DCBA | DCBA | 0.5616 | 0.4654 |
| wire | B | ABCD | ABCD | 0.7191 | 0.5645 |
| pages | C | CDBA | CDBA | 0.6510 | 0.7045 |
| tail | D | CDAB | CDBA | 0.6038 | 0.4530 |
| alias | A | BADC | BADC | 2.1635 | 2.3782 |
| width | B | BDCA | BDCA | 1.4901 | 1.4359 |
| bounds | C | DBCA | DBCA | 0.9113 | 0.6737 |
| retry | D | DCAB | DCAB | 3.2188 | 2.9006 |
| deadline | A | ABCD | ABCD | 0.7547 | 0.5508 |
| dependency | B | DBCA | DBCA | 0.0545 | 0.1174 |
| cache | C | DCBA | DCBA | 0.8222 | 0.8225 |

An earlier attempt ended with SIGTERM before the receipt was complete. Only the complete rerun supplies these results. The 22 earlier rows visible in the progress log showed the same winners and rankings.

This sample cannot establish a coding advantage or general equivalence. It uses short answer selection, a single option order per question, no retries and no generated programs or tool use. The two files were tested on the same host under overlapping load, so no timing comparison is reported. The Strix lab executable has no console admission path. The instruction scan covers the compiled executable. No PS4 inference result follows from this test.

## Reproduce

Build the [pinned patched llama.cpp sources](../README.md) with the [static Jaguar flags](../jaguar/README.md) through the llama target. Run on Strix from the repository root in an isolated runtime, with `CC` and `CXX` set to the musl GCC 16.2 pair and `OBJDUMP` set to GNU objdump. Use the existing source and static library paths, both original GGUFs, and a fresh output directory.

```sh
runtime-test -- python3 -B -m references.loyal_dense.choices.run \
    "$PATCHED_SOURCE" "$JAGUAR_BUILD" "$ORIGINAL_GGUF" "$CHIPS_GGUF" "$OUTPUT"
```

A completed run leaves only the paired JSON. An interrupted run may leave partial.jsonl and temporary build products. The model inputs are opened read-only and passed to each process by file descriptor.
