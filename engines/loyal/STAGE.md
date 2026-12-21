# Staging Loyal 6GB on one original PS4

[stage.h](stage.h) schedules the 400 TQ1_0 projections in the original [LoyalAI/loyal-6gb](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693) trunk. The scheduler computes offsets, reserves slots and tracks outstanding reads. The caller owns memory, transfers, visibility checks, submissions and fences. No GPU operation is performed by this library.

## Placement

Use [dense_replay.py](dense_replay.py) to derive placement from the verified GGUF inventory. Flatten `groups()` in order. Each item records its exact original byte count and either a permanent GPU offset or a host bank offset. A host item can also have one preloaded GPU copy in unused KV space. Absent offsets are `UINT64_MAX`. GPU offsets refer to one logical address range starting at the 896 MiB VRAM prefix, while bank offsets refer to a separate host allocation.

The caller must validate the source hash, tensor identities and fixed non-projection regions. Creation checks the projection ranges, overlap, alignment, two-slot capacity and the measured console budget. The [placement receipt](../../qualification/evidence/2026-12-21/loyal/dense-replay.json) reserves 32 FP16 K or V planes of 16,384 rows × 2,048 bytes, FP32 recurrent state, two 18,800,640-byte transfer slots, and runtime and OS headroom.

## Lifetime and ordering

1. Create a fresh scheduler **only after** placing and verifying resident weights, the host bank and every declared alias. Never reinitialize it over used KV storage unless the aliases have been restored and verified.
2. Serialize all API calls. Call `loyal_stage_begin(pos0, rows)` before writing any KV row, including speculative or pending rows. It reserves positions through the exclusive end `pos0 + rows` for batches of 1–32 rows. The high-water mark cannot decrease on rejection, rollback or prompt reset. A batch waits for every previous batch reader to retire.
3. Call `loyal_stage_next` once per projection and use the returned offset for **all** rows of that microbatch. Only `LOYAL_STAGE_COPY` needs a transfer. For a copy, move exactly `bytes` from the host bank to the indicated slot, confirm visibility and validate before use. On `BUSY`, retain the existing ticket and await its reader fence. On `DONE`, all projections were submitted and readers may still be in flight.
4. Bind the ticket to the last GPU reader for this projection. Call `loyal_stage_submit` immediately upon acceptance, before cancellation or further scheduling. The next slot alternates only on accepted copies. An operation that was never submitted may be abandoned by cancelling the batch.
5. Call `loyal_stage_complete(ticket)` only after observing completion of every accepted reader through that ticket in a single FIFO. A higher ticket retires earlier tickets. A timeout, cancellation request or failed wait supplies no completion evidence. Unknown submission status requires retaining the allocations until the device owner resolves it.
6. On error call `loyal_stage_cancel` to stop future scheduling. It is terminal and leaves outstanding tickets owned. `loyal_stage_destroy` returns `BUSY` until those tickets retire and the sweep is finished or cancelled. Release backing buffers only after successful destruction and any separate runtime ownership checks.

An alias remains valid while the maximum reserved position count times 2,048 is at most its byte offset within its plane. At equality the write ends immediately before the alias. One further position permanently retires the alias for this allocation. The host copy remains intact.

| Maximum reserved positions | Aliases | Copies per batch | Transfer bytes per batch |
|---:|---:|---:|---:|
| 1–1,264 | 128 | 136 | 1,589,207,040 |
| 1,265–4,504 | 96 | 168 | 1,801,543,680 |
| 4,505–9,904 | 64 | 200 | 2,155,438,080 |
| 9,905–13,144 | 32 | 232 | 2,367,774,720 |
| 13,145–16,384 | 0 | 264 | 2,580,111,360 |

These are scheduled payloads. A 32-row prefill batch amortizes one sweep across 32 rows. Autoregressive single-token decoding still incurs one sweep per token. No console throughput or thermal qualification follows from the byte counts.

## Host checks

Build CMake target `loyal_stage_test` and run CTest case `loyal_stage_contract` under runtime isolation on Strix. The synthetic placements reproduce the published projection sizes and deliberately group copies to stress slot reuse. The tests cover the last legal alias position and first overlapping position for every boundary, pending rows, rewinds, invalid ranges, failed submissions, cancellation and ordered fence retirement. The test allocates only scheduling metadata.
