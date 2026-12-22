# Fetch each known Engram page once

**The first 16,320 IDs of the log example requested 16,629 pages, down from 33,434.** For the 15,916-ID code example it was 121,908 instead of 168,486. The new reader can deduplicate an entire known input and still produce the same packets in the original order. At 443 IDs all savings vanished during generation. Keep the existing path on the attended builds.

## Implementation

[Pack of Pups v2](PUPS-DIALECT.md) uses token history, with different pair and triple lookups. The [ordinary reader](../engines/loyal/storage/records.c) gathers up to 64 positions, checks a small row cache, sorts misses by page and authenticates each page before copying. A page may be needed in several subsequent chunks. The private `PUPS_SWEEP_LAB` link changes **how many known positions the same gather can inspect**. No table conversion, expert changes, replanning of generation or new kernel feature is required.

1. For one already tokenized segment, advance a private copy of the exact history, including EOS resets. Generate 16 row IDs per position using the published head geometry. Reject an invalid token before submitting any work. Preserve the 64-ID limit of the original entry point.
2. Keep the page, row and destination index in a 12-byte record per row. Sort once on page ID. Read at most eight distinct pages at a time through the existing guarded, authenticated storage interface. Scatter all required packets from each page, preserving the trit phase and scale bytes.
3. Publish history only after success. Feed the original chronological chunks into [the same gate and convolution](../engines/loyal/pups/graph.h). No prompt activation is reused by another request. On feedback the next address is unknown until token selection, so process one position normally.
4. Release the packet buffer after layer 1. In a striped schedule the lookup domain stops at that stripe boundary. A restored branch would require its own exact history. The current [integrated test](../engines/loyal/pups/layer_prefill.h) starts with one empty model.

## Where the savings come from

[Measured on Strix](../qualification/evidence/2026-12-21/loyal/morning/sweep.json) with real prepared pages and an empty application cache at the start of each process. The host file cache was uncontrolled. The last columns count **additional** pages during generation. Identical recorded IDs were replayed for every width. The packet hash includes prompt and feedback in order.

| Input | Prompt pages, 64 | Width 512 | Width 2,048 | Entire prompt | Feedback, 64 | Feedback, entire |
|---|---:|---:|---:|---:|---:|---:|
| Log 443 | 4,731 | — | — | 4,719 | 269 | 281 |
| Log 2,048 | 10,313 | 10,327 | 9,944 | 9,944 | 405 | 377 |
| Log 4,096 | 13,927 | 13,642 | 13,093 | 12,099 | 459 | 412 |
| Log 16,320 | 33,434 | 31,167 | 26,824 | 16,629 | 525 | 465 |
| Code 3,306 | 37,796 | 36,818 | 34,868 | 33,151 | 48 | 45 |
| Code 8,810 | 94,173 | 91,681 | 86,571 | 74,779 | 48 | 46 |
| Code 15,916 | 168,486 | 164,174 | 154,219 | 121,908 | 48 | 47 |

Each page is 4,096 bytes. The entire log at 16,320 plus 50 feedback steps saved 16,865 reads, or 69,079,040 bytes. The 15,916 code input alone saved 46,578 reads, or 190,783,488 bytes. These are Engram reads only. A 50% reduction in one component cannot establish a 50% speedup. It can matter if page latency dominates.

The first row illustrates a real regression risk. Sorting a wider window affects which rows remain in the cache. The full-prompt win was twelve pages and feedback lost twelve. Even prompt reads increased for the 2,048 log at width 512. The 2,048-wide test on that input already covers the whole prompt.

An [independent Python test](../tests/test_loyal_sweep_reference.py) regenerated the IDs from the pinned multipliers and token streams. It reproduced every 64-position baseline and full-prompt page count. A cold, whole-prompt sweep already reaches the unique-page minimum for this layout. Of 273,229 pages across seven separate prompts, 20,996 immediately follow the preceding page in file order. Even perfect joining of all those pairs could reduce per-page requests by at most 7.68% while leaving payload unchanged. On the code input with 121,908 pages the eight-page group boundaries leave 12,278 possible joins. The depth-four submission boundary in this build leaves only 10,556. None of this counts server RPCs.

## Integrated model check

The full model also ran on the [443](../qualification/evidence/2026-12-21/loyal/morning/gather-443.json),
[4,096](../qualification/evidence/2026-12-21/loyal/morning/gather-4096.json)
and [16,320](../qualification/evidence/2026-12-21/loyal/morning/gather-16320.json)
log inputs. Each produced the expected 51 predictions and all complete
vocabulary and raw routing hashes, including 654,800 layer rankings on the
longest request. Both prompt and feedback Engram byte totals matched the
standalone reader above. All expert byte counts stayed identical to their
respective eight-chunk controls. The cache stayed at 2,048 slots for the
first two and 1,920 for the third. The longest run charged 5,628.66 MiB
including system headroom. It left less than 4 MiB unassigned. Do not copy
this slot count onto a live machine.

## Does the combined change pay for itself?

The [integrated test](../engines/loyal/pups/combined.py) fits both the sweep and [post-prompt expert cache growth](PUPS-GROWTH.md) inside the same synthetic 5,632 MiB budget. It starts with fewer slots to pay for the sweep and ends with 2,701. The fixed control keeps its own maximum slots throughout. These totals count logical expert and Engram bytes for one entire prompt and 50 feedback positions. They exclude dense startup and all other activity.

| Log IDs | Starting slots, fixed → combined | Fixed bytes | Combined bytes | Reduction | Saved beyond growth alone |
|---|---:|---:|---:|---:|---:|
| [443](../qualification/evidence/2026-12-21/loyal/morning/combined-443.json) | 2,566 → 2,563 | 8,831,906,304 | 8,707,705,856 | 1.41% | 850,688 B |
| [4,096](../qualification/evidence/2026-12-21/loyal/morning/combined-4096.json) | 2,411 → 2,406 | 9,979,648,512 | 9,791,622,656 | 1.88% | 6,829,312 B |
| [16,320](../qualification/evidence/2026-12-21/loyal/morning/combined-16320.json) | 1,940 → 1,924 | 10,809,275,648 | 10,190,652,160 | 5.72% | 66,526,976 B |

On the longest case, starting 16 slots lower cost three extra expert fills during generation compared with growth alone. Subtracting those 2,552,064 bytes from 69,079,040 saved Engram bytes leaves the last column. At 443 the page saving was zero and cache replacement happened to save one expert fill. No monotonic improvement is guaranteed.

The three full generations matched the complete score and router digests. The driver also checked predicted expert fill counts at every step and verified the input hash and both Engram phase totals against the independent sweep. The planned miss-order digest is a prediction. This executable reports counts only. The final cache leaves only 770,304 bytes beyond the budgeted charges. Treat this as a feasibility experiment under simulated availability.

## Why this remains private

The static musl test pays 512 bytes per token for packets, 192 for sorting and four for the ID copy. Its [budget](../engines/loyal/pups/layer_prefill.h) uses the maximum admitted stripe rounded to a whole 64-token chunk, rounds the resulting bytes up to whole MiB and adds another MiB. At 16,320 that is **13 MiB**. The formula assumes the in-place sort in the tested musl link. Check library workspace independently before using a different libc. Also check allocator overhead, the resident high-water mark and page pressure. Fewer available expert slots can erase part of the saving.

The [standalone test](../engines/loyal/storage/test_sweep.c) checked 1, 65, 129 and 16,384 positions against the bounded reader. It includes a one-ID tail after a 128-ID window ending in EOS and a separate feedback token. An oversized input, zero input, bad last ID and expansion of the ordinary API were refused. Injected cancellation after eight reads left history unchanged and cleared the packet output. The original retry still had cancellation active. A [separate retry](../qualification/evidence/2026-12-21/loyal/morning/retry.json) in `test-retry` disarmed cancellation and checked every output byte before retrying. The same handle refused the first ID with no new reads and unchanged history. A fresh process read the same first ID successfully in 16 pages. No second proposal can rely on a failed output. This proves neither bounded cancellation latency under hard NFS nor PS4 readiness.

## Reproduce

Use the [CPU setup](PUPS-CPU-CROSSOVER.md), the prepared page bank, `stripe` and `code-tests` siblings and an empty output directory. With `PUPS_BUILD_EXPERIMENTS=1` in the layer build, `test-sweep` tests authenticated storage alone and `test-gather` runs the complete graph. Use only isolated compute. The [storage driver](../engines/loyal/storage/sweep_lab.py) verifies prompt and transcript hashes against the [previous capacity tests](../qualification/evidence/2026-12-21/loyal/layer/row-capacity.jsonl). Keep the original private `stripe/group-N-8.jsonl` and `stripe/layer-N.ranks` for each log length N. The graph drivers use the archived sweep and gather receipts as references. To validate a fresh chain, compare the new packet and page evidence to those references separately. The graph driver checks the original vocabulary and rank hashes, every reported logit, all expert counters, phase boundaries and expected Engram bytes.

```sh
./test-retry ../pages 443 0 < ../stripe/443.u32
head -c 4 ../stripe/443.u32 | ./test-retry ../pages 1 1
python3 -B -m engines.loyal.storage.sweep_lab
for n in 443 4096 16320
do
  python3 -B -m engines.loyal.pups.long_group "$n" E --run
  python3 -B -m engines.loyal.pups.combined "$n" --run
done
```

Run the following separately from the checkout with `PUPS_GROWTH_STRIPE` pointing to the private stripe directory and `code-tests` beside it.

```sh
python3 -B -m unittest discover -s tests -p 'test_loyal_sweep*.py' -v
```
