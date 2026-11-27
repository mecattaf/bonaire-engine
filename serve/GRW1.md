# GRW1 parity transport

Source contract: Fanom2813/garlic-llm `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee`, `chat/api.c:138` and `chat/api_run.inc:269`. Upstream Garlic's OpenAI HTTP API remains a separate contract. This file specifies the fork's raw transport and the instrumentation patch; it does not claim a Linux inference server exists.

`POST /v1/raw`, `Content-Type: application/octet-stream`. One request owns the engine. An optional existing Garlic bearer key applies. The response is `text/plain`, newline terminated, with the connection closed at completion. All request integers and floats are little endian.

The original 28-byte header is `struct <4sIIfIII>`: magic `GRW1`, number of prompt tokens, `max_new`, temperature, seed, number of stop IDs, flags. Stop IDs then prompt IDs follow as uint32 arrays. Flag bit 0 disables prompt-cache reuse. Original forks silently ignore other flag bits; an instrumented request therefore requires an explicit `i` acknowledgement, never an inferred capability.

With bit 31 set, the header is immediately followed by `<4sIII>`: magic `BGI1`, exact allocated `max_seq`, run key, count of full-row positions. The position array follows, then the ordinary stop and prompt arrays. At most 64 stop IDs and 64 unique positions are accepted. A position names the logit row after the token at that absolute position; the last prompt row is `n_prompt - 1`. The run key becomes eight lowercase hex digits, never an arbitrary path.

| Bit | Meaning |
|---|---|
| 0 | Ignore the prefix cache |
| 1 | MTP off for this request |
| 2 | MTP on for this request; fail unsupported when no head is loaded |
| 3 | Disable all stop tokens, including model EOS and explicit stop IDs |
| 4 | Return SHA256 and top-64 for each emitted token's source logit row |
| 5 | Save full F32 rows at the specified positions |
| 6 | Return dispatch EOP records; profile runs are separate from timing runs |
| 7 | Require before/after clock probes; fail unsupported without optional clock patch and pinned diagnostic bytes |
| 31 | BGI1 extension present |

Unknown flags and contradictory MTP flags are errors. The `max_seq` field is the actual cache-layout cap, not a request-only limit: the server must reject a mismatch. The Orbis patch reads `/data/garlic_instr/max_seq.txt` during initialization to choose the control's 8192 or 16384 layout. Changing that file requires an app restart by the operator. It does not edit `model.idx` or `kernels.bin`.

| Event | Meaning |
|---|---|
| `c <reused> <prompt>` | Cache reuse count and total prompt count |
| `p <read> <seconds>` | Prompt tokens actually read and prefill wall time |
| `t <id> [<id> ...]` | Generated token IDs; multiple IDs are MTP keeps |
| `d <stop\|length\|cancel> <n> <seconds>` | Terminal event; the donor sends the stop token but excludes it from `n` |
| `e <message>` | Error; `e unsupported ...` maps to exit 30; `e governor ...` maps to exit 40 |
| `i <JSON>` | BGI1 acknowledgement: protocol, max_seq, run key, advertised capabilities and artifact hashes |
| `l <JSON>` | `position`, `sha256`, `top64` as `[token_id, value]` pairs; optional full-row receipt |
| `x <JSON>` | `kernel`, `layer`, `position`, `position_count`, `phase`, `submission`, `dispatch`, `groups`, `local`, `start_ticks`, `end_ticks`, `tick_hz`, `calibrated` |
| `k <JSON>` | Optional clock probe: before/after phase, pinned bundle SHA, raw three-case EOP/S_MEMTIME/TSC samples and frequency candidates; calibration remains false |
| `m <JSON>` | MTP counters, memory and clock observations; unavailable values remain null |

Rows use the complete control vocabulary in model head-row order, with token IDs from the model's `ids` table. SHA256 hashes the little-endian F32 bits, without canonicalizing negative zero or rounding. Top-64 values are serialized with enough decimal digits to round-trip F32. Full rows are emitted as raw `.f32` on Orbis; the operator copies them unchanged and the host may compress them to `.f32.zst` after hashing. Never treat a missing row as a successful comparison.

`bench/grw1.py` encodes/decodes this transport. `bench/run.py` writes `run.json` before connecting, preserves tokens/digests, and requires acknowledged instrumentation. It makes no console discovery or connection by itself. A token-only comparison reports token identity, while max-absolute logit error and KL remain null until supplied with full-row references. Missing telemetry is explicit and cannot qualify the platform clock or thermal gates.

## Unknowns and proposed defaults

Actual clock calibration, temperature availability and console measurements remain unqualified. A Strix mock is protocol evidence only. The Orbis patch advertises profile support and marks its raw EOP ticks uncalibrated. The frozen default package rejects SCLK requests; `series-clocks` adds the same pinned `clock_chain` code used by Linux, loaded separately from `/data/garlic_instr/diagnostic-kernels.bin` (SHA256 `fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5`). It executes one wave64 at 32768/65536/131072 loops with 64 dependent adds each, before and after the case. `k` records preserve distinct EOP/S_MEMTIME domains, startup-TSC wall samples and frequency candidates. They always declare `calibrated:false` and `mclk_qualified:false`; qualified SCLK fields stay null. Probe work is excluded from model timings and dispatch profiles. Profile storage is bounded and fenced; no profile tok/s is recorded. The acknowledgement includes observed `kv_codec`, `tq16_capable`, `tq_split_active`, `active_v_int8` and `tokens_per_submission`. A missing or mismatched loaded codec cannot qualify a run. `input_fixtures.rope` reports SHA/file/bytes/positions/dimensions for the actual F32 RoPE bytes; `input_fixtures.tuning` reports SHA/file/bytes for canonical SWAR/MM choices. The harness records both observed hashes and requires matching exact input fixtures for a real control comparison. `tq16` is capacity/ABI support, not KV precision.
