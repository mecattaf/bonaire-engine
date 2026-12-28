# Working with the original PS4 memory budget

28 December 2026 · [Quantized image decoders](IMAGE-LABS.md) · [Qwen4 setup](../engines/qwen4/README.md) · [Engram layout](../engines/engram/GROUPS.md) · [Exact prefix reuse](PUPS-BRANCHES.md)

These are local storage and GPU **experiments**. HIP results come from gfx1151. Bonaire ISA audits cover offline code generation. None of the additions installs a model, touches a console, enables the CLI or qualifies a PS4 runtime. Preserve original weights, FP16 KV, FP32 accumulation and recurrent state, and the 16,384-position validation target. Use an isolated network namespace with only loopback, trusted immutable local inputs and separate working directories on compute.

## Prioritize storage stalls

[Garlic 1.23](https://github.com/leonardo-alegria/garlic-llm/tree/6b7dee70698a2dd21d0e9509316a23bff6e1557c) uses mixed precision, frequent-row placement and batched work. Its [9B converter](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/pc/convert_9b_q4s.py) applies Q3s to gate and up projections, with Q4s for down projections. On that shape the bit difference frees 384 MiB. [The training notes](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/CREDITS.md#L59) describe layer calibration followed by output-aware tuning. Treat the choice of tensors as model-specific. These labs preserve the released encodings.

Both sparse targets choose eight of 256 experts per layer over forty layers. Their packed expert banks occupy 8.71 and 19.50 GB respectively. Selected bytes per position total 272 and 609 MB before reuse. The [1660 Super setup](https://gist.github.com/Cavemanmining/ec39cc29b95909b529c5740d15d53b1e) has substantial additional host memory. The original console shares 8 GB between CPU and GPU. A cache miss can reach a rotating disk. Compare expert fills, actual read calls, uploads and decoded output separately.

## Pups v2

The opt-in strip policy counts recent expert choices near the end of one prompt tile, ranks retention by layer, and orders reads by file offset within the scheduled work. This uses the **current prompt only**. All prompt and feedback positions still execute the actual eight experts. The scratch option subtracts extra space beyond the 64-row control from the mapped slots. The scalar reference and strip both run, so this is deliberately expensive. Prepare the Pups source, bank and pages as in the existing indexed lab. Supply the verified local HIP modules and a pinned compiler for the C reader.

```sh
python3 -B -m references.loyal_gpu.strip_graph "$PUPS" "$TOKENS" \
    --lab "$LAB" --tiles 164 --feedback 63 --charge-scratch --tail
```

Compare with the same command without `--tail`. The two independent Strix runs for each case agree on every position’s logits, routes, router scores and hidden states by hash, plus all 64 end-of-tile state checks. Feedback includes 63 steps.

| Prompt rows | Expert fills, control → tail | File reads, control → tail | Uploads, control → tail |
|---|---:|---:|---:|
| Review, 164 | 8,447 → 7,776 | 8,447 → 4,840 | 14,769 → 14,489 |
| Implement, 148 | 8,313 → 7,765 | 8,313 → 5,082 | 14,456 → 14,719 |

A read can cover several adjacent fills. A call to pread does not establish a physical seek. The second row shows why to keep upload accounting. Review was used to tune the policy.

## Qwen4Exp

Use the main-only packed file and index. The comparison policies are mutually exclusive.

```sh
python3 -B -m engines.qwen4.disk_lab "$MODELS" code --modules "$LAB" \
    --vocab "$VOCAB" --slots 480 --host 552 --steps 256 --predict
```

Compare with `--mixed`. The new policy estimates whether a resident will be needed in the next 48 visits. Age, frequency, score gaps around rank eight and two moving windows inform a fixed regression fitted on code and chat. The scores affect eviction only. The original router chooses the experts. Its logits, IDs and validity flag share one 1,060-byte record. Read once after the kernel. Reject disagreement about top eight or nonfinite scores. Discard the graph on any exception or sequence end.

On six other short prompts, 728 feedback steps, logical expert reads fell from 79.754 GB to 74.488 GB. Outputs, route hashes and all feedback vocabulary hashes matched. First prediction score vectors matched in separate paired checks. One more 550-position prompt saved 7.99% over 127 feedback steps. HIP buffers alone occupy 4,359,679,198 bytes and the two host pools another 2,102,722,560 bytes. This leaves little CPU and OS space. The policy adds a 1 KiB score transfer per layer versus reading IDs and validity alone. Time this trade separately before considering a console implementation.

## Conditional memory

The [optional half-packet reader](../engines/engram/GROUPS.md) groups all eight pair heads and all eight triple heads separately on disk. A small prior built from one repeated Pups format needs 367 groups, 94,208 bytes and a 3,672-byte index. It helps familiar prompts most. Keys identify exact input rows. Hidden state still changes the contribution of the rows and determines routing.

The read-only [interference pilot](PUPS-EDIT.md) is available with `python3 -B -m references.engram_keys.study "$PUPS/source" "$MODELS/main.bq4" "$VOCAB"`. It compares both tokenizers and addressing schemes over 72 fictional strings. A triple activated for 12/12 same-case paraphrases, 0/12 uppercase variants and two longer control names. Use the first match as the point beyond which a changed key could affect a snapshot. The included conservative simulation invalidates all older snapshots on a revision change and tests rollback. It performs no model edit.

The standalone `kernels/engram/rows.cl` can replace eight or sixteen lookup vectors in a separate research graph with authentic Qwen BF16 donor rows or their reference Q8_0 versions. On a small set of 32 swapped-label and prompt conditions, substituting BF16 moved Pups from 17 to 13 exact next-token hits and Qwen4 from 17 to 19. Qwen's two-choice preference stayed 28/32. The BF16 substitution also changed an average of 55.625 of the 320 expert selections at the final prompt position in Pups. These are changed identities. The actual extra read cost depends on residency. The donor and derivatives may differ in training. Reuse the released Pups trits and Qwen Q5_0 rows in the normal path.

## Qualification

[Compact records](../qualification/evidence/2026-12-28/resident/) include the offline bundle identities and Strix outcomes. Rebuild the grouped reader with `bash engines/engram/build.sh`, run `python3 -B -m unittest discover -s tests` with the repository's build dependencies, and follow the individual model instructions. Numerical checks do not measure disk service, thermal stability, OS fit or PS4 throughput.
