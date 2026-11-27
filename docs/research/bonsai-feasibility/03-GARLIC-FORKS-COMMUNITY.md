> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# 03 - Garlic's forks, issues and community, and a check of the repeated claims

Study date 2026-11-27. Part 3 of the Bonsai-on-PS4 feasibility study. Evidence tags: MEASURED (someone ran it; source linked), SOURCE (read in code/config at a pinned SHA), INFERRED (my arithmetic, shown), UNKNOWN (what would settle it). Nothing here was run on a PS4 by me. `gemini-prelude.md` was not used as evidence.

Scratch clones (reuse): `/tmp/bonsai-feas/garlic-llm` (remotes up=leonardo-alegria, origin=Fanom2813, bemor, dj, nick), `/tmp/bonsai-feas/{ps4-rocm,ps4-ai-benchmarks,PS4LM,aether-llm,llm-ps4,jupi,ps4-ki}`.

---

## 0. Answer first

1. **Garlic has no fork that adds a dense model with a different shape.** Every dense-model "addition" in the community is a same-shape Qwen3.5-9B fine-tune (abliterated, Claude-distill, coder) pushed through Garlic's own converter, plus Qwen3.5-4B. The only genuinely new architecture running natively on Orbis is **Maple Preview (20B-A1B ternary MoE) in Fanom2813's fork**, and it is the single most relevant donor for Bonsai because it is a ternary codec running on gfx7 through the Garlic engine. It was written with an AI coding assistant (commit trailer `Co-Authored-By: Claude Opus 5.5`) and checked against a NumPy reference plus on-console self-checks.
2. **The Bonsai 27B shapes hit hard-coded limits that bemor187's unrun DarkGarlic roadmap already enumerated**: `GQ_MAX 4` vs GQA 6, a 32-bit `full_mask` vs 64 layers, hidden 5120 / 48 DeltaNet value heads, compile-time `HEAD_DIM/ROPE_DIM/MAX_SEQ`. These are SOURCE-confirmed in upstream, and the planned fixes are untested on any console.
3. **New, and it changes the plan: a Linux data point exists for Bonsai itself.** Scottcjn's PS4 Pro Linux benchmarks (self-reported, receipts in repo) ran **Ternary-Bonsai-2-9B PTQ1_0 at 10.8 tok/s and PQ2_0 at 14.2 tok/s on the GPU through Vulkan**, versus **1.8 / 2.8 tok/s on the 8 Jaguar cores**. That is far below bandwidth (INFERRED 21 and 34 GB/s of a ~218 GB/s Pro), so a hand-compiled kernel path has headroom. The same repo reports a **Linux GPU-visible memory ceiling of about 3.9 GiB GTT plus 128 MiB VRAM on the Pro** (UNKNOWN whether that is a tunable). That ceiling, not kernels, is the first gate for the 7 GB target.
3b. **Claim verdicts** (details in section 3): "21 tok/s without MTP, 31-39 with" is **supported for MTP-on by independent logs; the no-MTP 21 is author-only, but the engine timing in an independent log implies it** (INFERRED 47.6 ms per pass). "Maple ~104 tok/s" is **author-reported on a base PS4, with one independent PS4 Pro corroboration at 142-157 tok/s profiler / 75-119 tok/s wall**; no independent base-console number. "llama.cpp on PS4 CPU gives low single digits for comparable models" is **true for 9B-class (1.8-2.8 tok/s measured, Pro, ternary), false for <=2B (9-23 tok/s)**, and it is a Pro, not a CUH-1000.
4. **Deeper work than Garlic exists but is mostly platform-level, not model-level**: Scottcjn's `ps4-rocm` (first KFD on PS4 under Linux, plus a clang-kernels-on-PM4-queues bridge that is Garlic's execution model ported to Linux), JUPI, Felipe's Vulkan study, PS4-OpenGNM, PS4LM (CPU-only llama.cpp on Orbis). No second project runs a >=9B model through hand-compiled GCN kernels besides Garlic and its forks.

---

## 1. Fork and derivative census

Upstream: `leonardo-alegria/garlic-llm`, main `e8263d9cea086297d826092b668d5c86a89a793a` (1.20 restored; 1.21 withdrawn). Public history begins at the single commit "Garlic LLM 1.19" (2026-11-11), so the author's own model-adding history is not visible; his write-up is a paid 147-page PDF ("Nine Billion Parameters on a PS4", 19 USD, no chapter list on [garlicllm.dev](https://garlicllm.dev)). I did not buy it. **UNKNOWN: its contents; it is the one primary document that may contain the author's dead ends. Settling it needs the owner to decide to buy it.**

`gh api repos/leonardo-alegria/garlic-llm/forks --paginate` returns 35 forks (2026-11-27). `repos/Fanom2813/garlic-llm/forks` returns **0**: Fanom2813 is itself a fork. The task text's "leonardo-alegria/garlic-llm with Parakeet STT and Chatterbox TTS adapters" is **the upstream itself** (Parakeet and Chatterbox are upstream components, [README](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/README.md)), not a derivative.

Comparison done with `gh api repos/leonardo-alegria/garlic-llm/compare/main...<owner>:main` and local `git diff up/main...<remote>`.

| Fork | Divergence vs upstream | What changed | New-model workarounds? |
|---|---|---|---|
| 22 forks (bm6cen, Igevorse, jferguson6, syndicate-joe, CrackerCat, feiyunwill identical or 1 behind; Luckydynasty, KumarlakshmanG, yehorskorokhodko, djtrance, gairxx/langstation, leoneltst, psychoastronaut, HuntTech, juliosantos19822035-ops, lorenhsu1128, kamogeloshotholo-ai, lourinaldi, gcode9341, Yokushiro, akinjoye1990, Niskarsh, kael-tombo, magooney-loon, Goofyschooler, phrost1338cy, spinzar) | 0 ahead (MEASURED, compare API) | none | no |
| **Fanom2813/garlic-llm** `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` | 6 ahead, 42 files, +7001/-23 | Headless "Garlic Server" mode, `/v1/raw` token protocol, prefix snapshots, UDP discovery, Mac menu-bar app, Python proxy, **Maple engine** | **Yes: Maple (see 1.1)** |
| DJTOMATO/garlic-llm (branches `feat/api-tools-audio-neo`, `feat/v120-agent-maple-tasks-audio`, `abliterate-9b`) | main is behind; feature branches carry [PR 24](https://github.com/leonardo-alegria/garlic-llm/pull/24) (+10003/-335, 47 files, 6 commits) | Agent API, 2-slot prompt cache, ports Fanom's Maple engine, model switcher (`engine_unload`), task queue, TTS; **PS4 Pro native "Neo" mode** (PR 6) | Neo tuning only: `pf_rows` 64, K=3, direct-memory cap 4736 vs 4608 MiB; `abliterate_9b.py` patches q4s weights in place by HTTP range |
| **bemor187/garlic-llm** (`darkgarlic`, `darkgarlic-cluster`, `-2x`, `-3x`; pin `bf23600b2e764c0a5f00a3dc551b4cfaec53eb16`) | 1 ahead on main; branches 830-5055 lines | Abliterated 9B converter (`pc/local_qwen35_9b.py`, CPU-only), model-override folder, **layer-sharding cluster** (planner, shard tool, wire protocol, host tests) | **Planned, not run** (see 1.2). Its own CLUSTER.md: "None of it has run on a PS4." |
| **nickrobertsz/NickLabs-AI-at-Garlic-LLM** `d7aeaea8b38bcddeb032e2bc4c4266328bee22bd` | 3 ahead, 101 files | Multi-console hub (Docker), Ollama/OpenAI/Anthropic API, **CPU-only NumPy port of Garlic's Qwen3.5 converter** (`nickai/hub/nlag_hub/convert/qwen35.py`), size and shape gate | Shape gate and 4B conversion (1.3) |
| paultm214-wq/garlic-llm | 1 ahead, 28 files | Home Assistant Wyoming server (Parakeet STT, Chatterbox TTS, openWakeWord reimplemented in C on CPU), Qwen3.5 tool calling | A small new model (openWakeWord) added by converter + NumPy ref + C host tests; co-authored by Claude Opus 5.5 |
| germanf/garlic-llm-oc | 11 ahead, 8 files | Durable task queue, Brave/DuckDuckGo search bridge | no |
| sacksso/Sackso_garlic-llm_Testing | 50 ahead ("Add files via upload"), 92 files | A coding-agent app layer in C (repo map, patch, verify, workspace, zip, profiles, CI workflow). `engine.c` only +10 lines | no; no kernel or shader change |
| tails1154/garlic-llm | 2 ahead | The OpenAI API that upstream merged (PR 1) | no |
| (not forks) helloitu/aether-llm, FelipeSales18/llm-ps4, kamdog6414/jupi, Scottcjn/ps4-rocm + ps4-ai-benchmarks, celaya-solutions/PS4LM, Elias296/ps4-ki | separate projects | see section 4 | n/a |

### 1.1 Fanom2813: how Maple was added (the clearest "new model" example)

SOURCE (all at `0dbdb782...`): files added by commit `a930e58` ([Fanom tree](https://github.com/Fanom2813/garlic-llm/tree/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee)):
- `chat/engine_maple.inc` (939 lines), `shaders/maple.cl` (963), `pc/maple/{convert_maple,gguf_maple,maple_ref,check_converted,build_kernels}.py` (~745), edits to `chat/engine.c` (+59: `maple_init` dispatch when `model.idx` magic is `PMAP`, `asset_path()` so a model folder overrides package assets), `shaders/attn.h` (+30: `ATTN_WINDOW` sliding-window ring, `ROPE_DIM == 0` for no-RoPE global layers). About 2,700 lines for one architecture plus codec (INFERRED sum).
- **No requantization.** The converter takes the published `maple-preview-TQ1_0-head-Q4_K.gguf`, keeps ggml TQ1_0 bits, and only rearranges: per row `qs`, then `qh`, then f16 scales ("t1p"), then `--t1i` interleaves 64-row tiles at dword granularity so a wave reads 256 contiguous bytes per dword ([convert_maple.py L1-L60](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py#L1-L60)). This is the pattern the owner's "repacking is allowed only if numerically exact" rule describes, already done once for a ternary format.
- **Ternary decode on gfx7**: `mv_t1` decodes a base-3 byte to a trit with `((byte*m3 & 255)*3) >> 8`, five trits per byte, multiplied against f32 activations, 4 rows per workgroup, one row per wave, wave sum by `ds_swizzle` + `readlane`, no LDS ([maple.cl L38-L100](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl#L38-L100)). Comment L41-42: "the layout proven on the console; bigger groups and per-wave row loops gave wrong rows". That is a hardware workaround recorded in-source.
- Embeddings stay on disk (0.6 GB, CPU reads a row per token, 8192-row RAM cache, 32 MiB); GPU file is 4.3 GB ([docs/SERVER.md L1-L60](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/docs/SERVER.md#L21-L46)). KV is FP16 (not Garlic's 4-bit TurboQuant); context 16K, and the author states going further "needs an 8-bit attention cache (the PS4's 4.5 GB is nearly full)".
- Verification scaffolding: NumPy whole-model reference (`maple_ref.py`), `check_converted.py` against the GGUF, on-console "kernel checks" at start (`engine_maple.inc` L597 prints "all ok"/"SOME FAILED"), per-stage GPU timestamp profiler every 64th token.
- Maple config (HF `deepgrove/maple-preview/config.json`): 24 layers, hidden 2048, 3:1 sliding:global attention, 256 experts top-8, expert FFN 512.
- INFERRED bytes per token: 24 layers x (8 experts x (1024x2048 + 2048x512) + attention 3072x2048 + 2048x2048) = 857M ternary weights x 54/256 B = 181 MB, plus Q4_K head (~151.9k x 2048 x 0.5625 B = 175 MB, vocab assumed 151,936) = ~356 MB. At the reported 8.7 ms GPU/token that is **~41 GB/s, about 23% of 176 GB/s**. So Maple is dispatch- and ALU-bound (~12 dispatches per layer per token, 24 layers), not DRAM-bound. For Bonsai this is the key caution: a ternary-decode kernel does not automatically reach Garlic's Q4 bandwidth efficiency (section 3.1).

### 1.2 bemor187: shape limits for the big models, enumerated (planned, unrun)

[ROADMAP.md at 2x](https://github.com/bemor187/garlic-llm/blob/bf23600b2e764c0a5f00a3dc551b4cfaec53eb16/docs/ROADMAP.md) and [CLUSTER.md](https://github.com/bemor187/garlic-llm/blob/bf23600b2e764c0a5f00a3dc551b4cfaec53eb16/docs/CLUSTER.md) list the engine's model-shape assumptions for Qwen3.5-27B, which has the same shape as Bonsai 2.5 27B (hidden 5120, 64 layers, 24 q heads / 4 kv heads, head dim 256, 48 DeltaNet value heads / 16 key groups, FFN 17408, per `evidence/bonsai-2.5-gguf-header.json`):

| Limit | Where (SOURCE, upstream `e8263d9`) | Bonsai 27B needs | Status |
|---|---|---|---|
| `GQ_MAX 4` q-heads per kv head | [attn.h L39](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/shaders/attn.h#L39) | 6 (24/4) | bemor estimates ~34 KiB LDS at 6; fix proposed, not built. `attn_tq.h` needs the same |
| `full_mask` is `uint32_t`, read as `x[5]` | [engine.h L146](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/chat/engine.h#L146), [engine.c L291](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/chat/engine.c#L291) | 64 layers (`full_attention_interval 4`) | bemor wrote `layer_mask.h` + test so `(i+1)%4` rule extends past layer 31; host-tested only. `MP_MAX_LAYERS 32` in Maple also caps layers |
| `HEAD_DIM 256, ROPE_DIM 64, MAX_SEQ 8192` compile-time in `qwen35.cl` | [qwen35.cl L6-L8](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/shaders/qwen35.cl#L6-L8) | same head dim 256: fine; context 16K via attn_tq | n/a for 27B, matters for Qwen 3.8 if rope differs |
| 64-row tile layout; Nick's `shape_problem()` rejects non-multiples of 64 | [qwen35.py](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/d7aeaea8b38bcddeb032e2bc4c4266328bee22bd/nickai/hub/nlag_hub/convert/qwen35.py) | INFERRED from the GGUF header: every Bonsai 27B quantized matrix has rows that are multiples of 64 (qkv 10240, gate 6144, q 12288, k/v 1024, FFN 17408, hidden 5120, vocab 248320 = 64 x 3880). bemor's fused DeltaNet in-proj is 16480 rows and needs padding to 16512; Bonsai's GGUF keeps alpha/beta separate (F32, 48 rows) so the fusion would be Garlic's choice | Nick states Qwen3.5 0.8B and 2B "do not fit the console's tile layout"; this gate is the reason |
| `SWAR_SPLIT_ROWS 12416` | bemor ROADMAP | FFN 17408 rows, 16.5k DeltaNet rows | "check" |
| MoE not in Qwen path | ROADMAP row | n/a | Maple engine is the only MoE donor |

None of the forks has a Hadamard-transform operator. Bonsai's GGUF metadata carries `prism.hadamard.*` (block 1024, input-last-dimension, per `bonsai-2.5-gguf-header.json`); **no donor exists for it** (UNKNOWN whether it is folded into the stored weights or must run on activations; settle by reading prism-ml's loader in llama.cpp fork `f702476`).

bemor's cluster numbers are planner arithmetic, not measurements: 27B over 3 consoles "~8 tok/s", 14B over 2 "~14". **Not evidence for performance.**

### 1.3 NickLabs: a converter that needs no Modal and no GPU

SOURCE: `convert/qwen35.py` is a "faithful port of Garlic's `modal_qwen35.py::convert_remote`" in NumPy only, with `estimate_bytes()`, `GPU_WEIGHT_BUDGET = 4.6 GB` (measured: 4B 2.37 GB loads; shipped 9B 4.86 GB), and a size/shape gate. README claims about **40 tok/s (Qwen3.5-4B) and 35 tok/s (9B) on two real consoles** (hardware and firmware not stated; no logs: REPORTED). The 4B being barely faster than the 9B (INFERRED ratio 1.14 for 0.49x the bytes) is a hint that per-token overhead or MTP behaviour, not weight bandwidth, dominates the dense path. UNKNOWN: confirm with a 4B log carrying per-stage timings.

---

## 2. Issues, PRs, discussions (read in full)

Upstream has no Discussions (`has_discussions: false`; GraphQL empty). 24 issues/PRs read via `gh api`; 19 maintainer-facing threads matter:

- **Model-swap policy (author's own words)**: [#3](https://github.com/leonardo-alegria/garlic-llm/issues/3) "not as a drop-in file ... a model with a different architecture would need new code, not just new weights". [#4](https://github.com/leonardo-alegria/garlic-llm/issues/4) "a coding fine-tune of Qwen3.5-9B ... has exactly the same tensor shapes ... Ornith-1.5-9B is one example ... you only convert the weights with the two scripts in pc/ (modal_qwen35_9b.py, then convert_9b_q4s.py). I haven't tried one on the console yet" (REPORTED, untested by author). MoE "Garlic's engine doesn't run yet" (before Fanom). [#16](https://github.com/leonardo-alegria/garlic-llm/issues/16): abliterated 9B "should work"; MTP head trained on stock weights "may get fewer drafted tokens accepted"; all-in-one package ignores `/data` weights because `/app0/models` is checked first.
- **Same-shape fine-tunes confirmed on consoles**: [#9](https://github.com/leonardo-alegria/garlic-llm/issues/9) base CUH-1001A fw 13.52 ran stock and `qwen3.5-9b-abliterated` converted with the `pc/` scripts, both with API and Chatterbox. PR 24's live-test output lists four resident 9B-class folders (`huihui-abliterated`, `claude-opus-distill`, `maple`, `sushi-coder`) on a Pro. This is MEASURED-by-community evidence that "plugin repeatability on the same graph" works for fine-tunes. The Ornith-1.5-9B `config.json` has the same text-config fields as Qwen3.5-9B (MEASURED, HF API: hidden 4096, FFN 12288, 32 layers, 16/4 heads, head dim 256, 32 DeltaNet value heads, vocab 248320, `full_attention_interval 4`, one MTP layer), so Garlic's engine shapes fit Ornith-1.5-9B. **But Garlic's converter requantizes** (Q4/Q3 q4s); using it on Ornith's BF16 is the requantization the owner flagged as an owner choice. Published Ornith Q4_K_M would instead need a Q4_K matvec path; Maple already has one for its head (`mv_q4k`), so this route needs no requantization (UNKNOWN: whether Q4_K_M's Q6_K tensors need another kernel).
- **Failure case**: [#19](https://github.com/leonardo-alegria/garlic-llm/issues/19), [#20](https://github.com/leonardo-alegria/garlic-llm/issues/20): v1.21 failed to launch with `CE-41839-5` on Pro fw 9.00/11.00/13.02 and a standard PS4; 1.20 worked everywhere; 1.21 withdrawn (commit `e8263d9`). Cause **UNKNOWN** (author: "while the cause of its failed start is found"). Lesson for the plugin design: a large feature merge (Nemotron ASR + CJK fonts) broke app start; keep model plugins out of the boot path.
- **Hardware-rule disclosures**: [#10](https://github.com/leonardo-alegria/garlic-llm/issues/10) author confirms `ds_read_b128` LDS bug from float4 LDS arrays, 64-bit fine; clang flags `-flat-for-global` and `-enable-ds128` off ([gpu.py L178-L183](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/gpu.py#L178-L183)); suggests Mesa avoid `ds_read_b96` too and cites a 2018 LLVM review about a gfx7 hardware bug. JUPI and Scottcjn independently arrived at the same two rules on Linux (section 4).
- **Maple threads**: [#17](https://github.com/leonardo-alegria/garlic-llm/issues/17) (author numbers and an independent Pro result), maintainer invited a PR with only the Maple engine and models folder; the Fanom PR has not been opened upstream as of today; DJTOMATO's PR 24 bundles it instead (open, 0 comments).
- **Coding-agent use, sustained load**: [#22](https://github.com/leonardo-alegria/garlic-llm/issues/22) and a #17 comment (snk3x, Pro fw 12.52): 52-54 tok/s steady; "think mode ran to the 1,024-token cap"; the author watched "the fans gradually increasing their speed" (screen recordings, no temperatures). Prompt-reprocessing cost ~20 s for 2,500 tokens (author's estimate from logs; INFERRED ~125 tok/s prefill).
- Everything else is compatibility reports, feature requests and sync PRs. **No thread discusses a model other than Qwen3.5-9B and Maple on a console, and none reports sustained multi-hour thermal behaviour.**

---

## 3. Benchmark ledger and verdicts

### 3.1 Ledger (every number found; link is the exact source)

| # | Hardware, firmware | Model / build | Ctx | MTP | Result | Source |
|---|---|---|---|---|---|---|
| 1 | Base CUH-1115A 500 GB, fw 13.50 (Wi-Fi) | Qwen3.5-9B q4s/q3s, v1.20 exp, API | 16384 configured | on, K<=2 | **34.9** chat (84 tok, 1.87 tok/cycle, 70% drafts kept), **42.7** code (378 tok, 2.49/cycle, 82%); engine log "GPU 47.6 + 4.1 ms per cycle", "35.0 tok/s in the engine"; first token ~0.7 s; model ready 54 s; GPU memory 4494 of 4512 MiB | [issue 11](https://github.com/leonardo-alegria/garlic-llm/issues/11) |
| 2 | Slim CUH-2215B 1 TB, fw 12.50 | 9B, v1.19 | 4K of 16K filled | on | 30-40 | [issue 8](https://github.com/leonardo-alegria/garlic-llm/issues/8) |
| 3 | Pro CUH-7215B, fw 11.00, base mode (Neo 0) | 9B, v1.20 | 16384 | on, K=2 | 35.1-41.2 (2.04-2.15 tok/cycle); cold prefill ~86.3 tok/s; direct mem 4608 MiB | [issue 5](https://github.com/leonardo-alegria/garlic-llm/issues/5) |
| 4 | same, Neo mode 1 | 9B, PR 6 tuning | 16384 | on, K=3 | 40.2-55.9 (2.07-2.99 tok/cycle, 81% kept); prefill ~117.1; direct mem 5120 MiB | issue 5 |
| 5 | Pro fw 12.52 | 9B v1.20 | n/s | on | 52-54 steady | [issue 22](https://github.com/leonardo-alegria/garlic-llm/issues/22) |
| 6 | "base/Slim", fw 11.52 (author) | 9B | 16K | on | 31-39 chat, up to 43 code; Pro up to 45 (base mode), 60 (native); voice mode ~22 (MTP memory lent to voice) | [README L17-L25](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/README.md#L17-L25), [garlicllm.dev](https://garlicllm.dev) |
| 7 | (author, unspecified) | 9B | n/s | **off** | ~21 ("about 21 tokens/s instead of 31-39"); [#16](https://github.com/leonardo-alegria/garlic-llm/issues/16) says "~21"; README cites ~22 only for voice mode | [issue 4](https://github.com/leonardo-alegria/garlic-llm/issues/4) |
| 8 | Base PS4, fw 14.00 (author of fork) | **Maple Preview** 20B-A1B TQ1_0 | 16K | n/a | ~104 writing (GPU 8.7 ms/token), ~80 at 14K; prefill ~200 (125 at 14K); follow-up turn <1 s via prompt cache | [issue 17](https://github.com/leonardo-alegria/garlic-llm/issues/17), [SERVER.md](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/docs/SERVER.md#L21-L46) |
| 9 | Pro fw 13.02 (manichardtiger), Garlic Server 1.22 | Maple t1i | ~2K prompt | n/a | profiler 142-157 tok/s (6.2-6.5 ms/token); wall via proxy: 74.5 short, 118.9 for 400 tokens, 11.1 for "2K prompt + 64", 92.1 cached follow-up; prefill 481 -> ~420 tok/s | issue 17 comment (text states "results are AI generated but tested by me") |
| 10 | "two real consoles" (unspecified) | Qwen3.5-4B / 9B via NickLabs hub | 16K | n/s | ~40 / ~35 | [NickLabs README](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/d7aeaea8b38bcddeb032e2bc4c4266328bee22bd/README.md) |
| 11 | PS4 Pro CUH-7xxx fw 12.00, Arch, kernel 7.3.4-Strawberry, patched Mesa 26.3.1 RADV (Linux, **Vulkan**) | **Ternary-Bonsai-2-9B** PQ2_0 (2.25 GiB) | `-c 16384` ok | n/a | **tg32 14.2**, pp128 85.9; CPU 8 Jaguar: tg 2.8, pp 3.7 | [llm.csv](https://github.com/Scottcjn/ps4-ai-benchmarks/blob/c224542c2528f9bff36117d79df7dfe2adde0cbb/results/llm.csv) |
| 12 | same | Bonsai-2-9B **PTQ1_0** (1.86 GiB), `-lm mmap` | n/s | n/a | **tg32 10.8**, pp128 58.4 ("24% slower than PQ2_0"); CPU tg 1.8 | llm.csv |
| 13 | same | Bonsai-2-9B Q2_0 (2.38 GiB) | n/s | n/a | tg 14.1, pp 85 | [README](https://github.com/Scottcjn/ps4-ai-benchmarks/blob/c224542c2528f9bff36117d79df7dfe2adde0cbb/README.md) |
| 14 | same | Bonsai-2-2B PQ2_0 (0.48 GiB) | 16K ok | n/a | tg 43.0, CPU 10.7 | README |
| 15 | same | Qwen3.5-4B Q4_0 | 16K ok | n/a | tg 23.7 / CPU 4.6 | README |
| 16 | same | Qwen3-8B Q3_K_S (3.51 GiB) | short | n/a | tg 9.4 (full GPU); Q4_K_M 4.68 GiB at ngl 30 (at the GTT cap) tg 7.7; Qwen3.5-9B Q3_K_S ngl 28 partial tg 5.8; Qwen3-14B Q4_K_M paged from HDD 0.01 | llm.csv |
| 17 | PS4 Pro (JUPI), Arch, `mesa-ps4 21.3.2` | Qwen3-0.6B blob, `-ub 1 -b 2` | 2048 | n/a | GPU 75.88 tg / CPU 19.34 tg | [JUPI benchmark](https://github.com/kamdog6414/jupi/tree/e76750add3f25514e75c0a045f67545fa6af9c35/benchmarks/2026-11-19-full-offload) |
| 18 | "original 2013 PS4", 1.6 GHz Jaguar, Arch, RADV (Felipe) | Qwen3-1.7B Q4_K_M, llama.cpp `dde879bc` | 4096 | n/a | llama-bench tg 12.50 GPU / 9.53 CPU; pp 169.6 / 25.8; app 11.93 / 8.93 | [llm-ps4 README L55-L61](https://github.com/FelipeSales18/llm-ps4/blob/264577222fc45d50ba71f16ea337d9573da89d72/README.md#L55-L61) |
| 19 | PS4 base, fw 11.02, **Orbis** homebrew, 2 CPU cores only | llama.cpp CPU: Qwen3 0.6B Q4_K_M / Qwen3.5 0.8B | 4096 | n/a | 6.5 tg (0.6B, 2 threads); 3-4 tg (0.8B) | [PS4LM BENCH.md](https://github.com/celaya-solutions/PS4LM/blob/b467c14d4b3958511c4e9674f5999aad3aa44002/docs/BENCH.md) |
| 20 | PS4 Slim (GoldenSend), Orbis native, Qwen3-0.6B | one pretokenized 2-position token, 196 submissions | 2 positions | n/a | no tok/s; 630,784 GPU outputs bitwise equal to reference | [aether issue 1](https://github.com/helloitu/aether-llm/issues/1) |
| 21 | PS4 (Elias296), Linux llama.cpp | Qwen3-4B | 4096 | n/a | "ca. 4 tokens/s" (README) | [ps4-ki](https://github.com/Elias296/ps4-ki) |

Not found anywhere: a base-CUH-1000 measurement of Garlic, of any Linux GPU path, or of any ternary model; any run longer than minutes; any temperature or power log; any 16K-context-filled decode rate except Maple's "~80 at 14K" and the Slim "30-40 with 4K filled".

### 3.2 Verdict: "~21 tok/s without MTP and 31-39 with MTP (9B)"

**Largely supported, with two qualifications.**
- MTP-on: MEASURED by three independent console logs (rows 1-3), 30-41 tok/s on base/Slim/Pro-in-base-mode, spanning fw 11.00-13.50. Acceptance dependent: drafts kept 70% (chat) to 82% (code); tokens per cycle 1.87-2.49.
- MTP-off 21: author statement only (rows 7), but the independent log in row 1 supports it by arithmetic. INFERRED: with MTP the engine does one verification pass of up to three positions per cycle in 47.6 ms GPU plus 4.1 ms other; (47.6+4.1) ms / 1.87 tokens = 27.6 ms/token = 36.2 tok/s, matching the logged 35.0; second request (51.5+4.6) ms / 2.49 = 22.5 ms = 44.4 tok/s vs logged 42.8. A pass that verifies three positions in about the same time as one decode step implies a single-token pass is about 47 ms = **~21 tok/s**, matching the author. Dense decode here is bandwidth-bound enough that batch 3 is nearly free. **Qualification A:** the 21 is a derived figure; no independent run with the MTP file removed exists. **Qualification B:** the README's "~22" is for **voice mode** (MTP memory lent to voice), the 21 for MTP removed; both describe single-token passes, so they agree.
- INFERRED effective bandwidth without MTP: 3880.148 MiB GPU weights (4.069 GB, [GARLIC.md](../GARLIC.md) ledger from the shipped `model.idx`) / 47.6 ms = **85 GB/s = 49% of 176 GB/s**. This is the efficiency a Garlic-class kernel has actually reached on dense Q4/Q3 and is the right anchor for estimates.
- Bonsai bracket (INFERRED, ignores attention, DeltaNet and KV time): Bonsai-2-9B PTQ1_0 is 1.86 GiB (2.0 GB). At Garlic's 85 GB/s: 2.0/85 = ~42 tok/s; at Maple's observed ~41 GB/s: ~20 tok/s. The Linux/Vulkan measurement (row 12) gives 10.8 tok/s = 21.6 GB/s on a Pro. **UNKNOWN which end a PTQ1_0 gfx7 kernel lands at; settled by a microbenchmark of a PTQ1_0 matvec at Bonsai-9B shapes on a CUH-1000 (decode ALU count per weight vs bytes per second).**

### 3.3 Verdict: "Maple ~104 tok/s"

**Reported by the implementer, plausibly right, not independently confirmed on a base console.** The 104 comes from the fork author on a base PS4 fw 14.00 with 8.7 ms GPU/token (115 tok/s GPU-only, so 104 including CPU/embedding/sampler overhead is self-consistent). Independent evidence is a PS4 Pro (36 CU, more bandwidth): profiler 142-157 tok/s, but wall-clock through the proxy 74.5-119 tok/s depending on output length, and 11.1 tok/s overall for a 2K-prompt request (prefill-dominated). Both reports are AI-assisted; no raw logs are attached to either. "104 tok/s" is **short-context decode only**, with ~1B active parameters and ~0.36 GB read per token (INFERRED above), so it says nothing about 27B dense decode; the only transferable fact is that ternary kernels with 64-row tile interleaving run correctly and fast on gfx7 under Garlic's execution model.

### 3.4 Verdict: "llama.cpp on the PS4 CPU gives low single-digit tok/s for comparable models"

The prior study correctly said no same-model 9B control existed. One now does for a **ternary 9B on a Pro**; no base-console 9B CPU control exists.

| CPU llama.cpp, 8x Jaguar | tg tok/s | GiB read per token | INFERRED GB/s |
|---|---|---|---|
| Bonsai-9B PQ2_0 (Pro 2.1 GHz) | 2.8 | 2.25 | 6.8 |
| Bonsai-9B PTQ1_0 (Pro) | 1.8 | 1.86 | 3.6 |
| Qwen3.5-4B Q4_0 (Pro) | 4.6 | 2.41 | 11.9 |
| Qwen3-4B Q4_K_M (Pro) | 5.58 | 2.32 | 13.9 |
| Gemma-4-E4B Q3_K_S / E2B IQ4_XS (Pro) | 3.6 / 7.5 | 3.60 / 2.78 | 13.9 / 22 |
| Qwen3-1.7B Q4_K_M (original PS4, 1.6 GHz, Felipe) | 9.53 | 1.03 | 10.5 |
| Qwen3-0.6B Q8_0 (Pro) / JUPI blob (Pro) | 22.9 / 19.3 | 0.59 | ~14 |

Verdict: for **9B-class**, 1.8-2.8 tok/s (ternary) is measured, and a Q4 8-9B would land near 2-3 tok/s on the same ~12-14 GB/s CPU ceiling (INFERRED from the Qwen3/Qwen3.5 4B rows, 11.9-13.9 GB/s: Q4_K_M 8B 4.68 GiB -> ~2.5-3). For <=2B, "low single digit" is false (9-23). Caveats: Pro, one run set (`-r 2`), a crypto-miner ran at nice 10 during rows from 2026-11-25 22:25 (flagged in the repo), ternary CPU kernels may be unoptimised. The previously cited Felipe 12.5 GPU / 9.6 CPU for Qwen3-1.7B is **confirmed from the raw README** (row 18).

Consequence for the Garlic comparison: Garlic's 21 tok/s vs a CPU 9B of 2-3 tok/s is probably about 7-10x, but still **not a same-model measurement** and should be labelled INFERRED.

### 3.5 Corrections to prior documents

1. `PS4-COMMUNITY.md` says no 9B CPU control and that the 8.5 tok/s Qwen3.5-9B Linux number is unverified. **Now:** Linux Qwen3.5-9B Q3_K_S measured at 5.8 tok/s with only 28 layers on the GPU (Pro; 4.02 GiB exceeds the GTT cap), Qwen3-8B Q3_K_S at 9.4 fully offloaded; the 8.5 figure still has no primary source, but 9.4 is the nearest real value. The Bonsai-9B rows (11-12) supersede "no ternary Linux data".
2. `COMMUNITY-DONORS.md` and `PS4-COMMUNITY.md` describe Linux Vulkan as the only Linux path and JUPI as the highest-value Linux donor. **Add:** Scottcjn's `ps4-rocm` includes `pm4bridge`, which runs clang-compiled gfx701 kernels on KFD PM4 queues with measured dispatch cost (10.7 us synchronous, 7.6 us asynchronous per dispatch, 2x1000 dispatches none lost) - this is Garlic's execution model on Linux, and it is the closest existing Linux analogue to the target runtime ([FINDINGS.md s2d](https://github.com/Scottcjn/ps4-rocm/blob/dc8658f054ee74992e33fbb001d98e32bf5e8ef9/docs/FINDINGS.md)).
3. `GARLIC.md` states the Orbis arena cap (4608 MiB base, 4704-5120 Pro-native) as a software policy. **Add:** the Linux side has its own reported ceiling (Pro: 3.9 GiB GTT + 128 MiB VRAM carve-out; Vulkan heaps 2682 MiB device-local + 1341 MiB host; "full GPU offload works up to ~3.5 GiB model file, bigger fails cleanly with device lost"). That is lower than Orbis' 4.5 GiB.
4. The task brief lists `leonardo-alegria/garlic-llm` as a derivative with Parakeet/Chatterbox adapters; it is the upstream. And `Fanom2813/garlic-llm` has zero forks (it is the fork).
5. The "reported 21/31-39" in the brief matches sources, but the README never states "without MTP"; the 21 lives in issue comments (#4, #16).

---

## 4. Beyond Garlic: other PS4 GPU-compute and LLM work

Searches: GitHub repository search (15+ queries), `gh` code/issue reads, WebSearch (news, Reddit-indexed, HN-indexed, YouTube-indexed queries). Reddit pages cannot be fetched from here (WebFetch blocked); the three author posts are cited in `PS4-COMMUNITY.md` but I could not re-read them. The owner's suspicion that deeper work exists is **partly true at platform level, false at model level**: press coverage (TweakTown, Neurohive, Xenospectrum, PBX Science, HWBusters, Gazlog, Teknoblog) all trace to the Garlic README; no HN thread, YouTube demo or forum thread beyond that surfaced in indexed search.

| Project | Platform | What it is | Evidence level |
|---|---|---|---|
| **Scottcjn/ps4-rocm** `dc8658f054ee74992e33fbb001d98e32bf5e8ef9` and **ps4-ai-benchmarks** `c224542c2528f9bff36117d79df7dfe2adde0cbb` (repos created 2026-11-25/26, owner is a crypto/AI company founder) | Linux (Strawberry 7.3.4 kernel) on a PS4 Pro | KFD registered for Liverpool/Gladius (5 kernel patches), patched Mesa (no FLAT, no 128-bit LDS, no compute queue), `pm4bridge`, memory-kind bandwidth study, Vulkan llama.cpp benchmarks incl. Bonsai | MEASURED by one author on one Pro, scripts and CSVs public, Mesa patch "written but not yet in this repo", no independent replication, AI-assisted, a miner co-running. ROCm AQL path is a documented blocker: Gladius MEC firmware "apparently doesn't implement AQL" |
| JUPI (kamdog6414) | Linux, PS4 Pro | Full-offload Vulkan, `-ub 1` workaround, LDS128 hypothesis | covered in `PS4-COMMUNITY.md`; credits Garlic's `ds_read_b128` finding |
| FelipeSales18/llm-ps4 | Linux, original PS4 | Matched GPU/CPU study, long-run hang disclosure | covered; adds reproducibility model |
| helloitu/aether-llm (July 2026, earlier than Garlic) | Orbis, llama.cpp CPU + optional GNM matvec bridge | GGUF serving; bridge dequantizes into a 1.5 GiB F32 cache | covered; GoldenSend's issue 1 adds an unreleased Q4_K x Q8_K gfx7 kernel with bitwise-equal 28-block Qwen3-0.6B single token, authored with Claude Code and Codex; archive not public |
| celaya-solutions/PS4LM | Orbis, 2 usable CPU cores | llama.cpp CPU homebrew | MEASURED CPU numbers (row 19); "No heart beat of Shell UI" warnings under 2 threads |
| Elias296/ps4-ki | Linux | web UI over llama.cpp Qwen3-4B | ~4 tok/s (README claim) |
| PS4-OpenGNM/{opengnm, vulkan-ps4} (July 2026), lateleite/freegnm-examples, markabrazuk336-maker/PS4GL_GNM | Orbis | clean GNM reimplementation, a Vulkan ICD over it, GLSL-to-GCN compiler | not inspected for compute dispatch; Orbis-side, not on the Linux path |
| PS5LM / PS5LM Plus (press only) | PS5, Vulkan llama.cpp | Qwen 3.8 27B IQ2_XXS reportedly ~20.7 tok/s at 11.4 GB shared memory, community RADV | **press-secondary**, README not read; PS5 bandwidth is far above PS4; do not extrapolate |

Nothing found in the wild runs a dense 27B model on a PS4 in any form.

---

## 5. The repeatable process the forks used to add a model

Distilled from Fanom (Maple), DJTOMATO (model folders, Neo), bemor (planner, shard, converter), NickLabs (converter gate), paultm (openWakeWord), plus upstream's `pc/` layout. All steps are code-level and verified from source above.

1. **Shape audit before any code.** Compare the target `config.json` with the engine's compile-time limits (table 1.2) and the 64-row tile rule. NickLabs' `shape_problem()` and bemor's `cluster_plan.py --config` automate this and match the real 9B GPU size to within 0.1 MiB (bemor's claim; the 3880 MiB agrees with the `model.idx` ledger).
2. **Converter from the published checkpoint to an engine layout** (Qwen: `modal_qwen35_9b.py` then `convert_9b_q4s.py`, or NickLabs' NumPy port; Maple: `convert_maple.py --t1i`). For Maple, **bits unchanged, only rearranged** (tile interleave), so no re-quantization.
3. **NumPy whole-model reference** (`qwen3_ref.py`, `maple_ref.py`, `parakeet_ref.py`, `t3_ref.py`, `s3gen_ref.py`, `openwakeword_ref.py`) and a converted-vs-source checker.
4. **OpenCL C kernels** compiled by LLVM for `-mcpu=bonaire` with two mandatory target-feature flags, with kernel descriptors fed through hand-built PM4 into a `kernels.bin` (`PKRN`). Hardware rules in force: no FLAT, no `ds_read/write_b128`, no scratch, non-coherent L1, L2 blind to CPU writes without an invalidate ([gpu.py L178-L183](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/gpu.py#L178-L183); `ps4-rocm` FINDINGS repeats the list).
5. **An engine include per model family** reusing the same memory block, command buffer, dispatch and submit plumbing, selected by the `model.idx` magic (`PMDL`, `PMQ5`, `PMAP`); model folders under `/data/garlic/models/<name>/` with per-model `tokenizer.bin` and `kernels.bin` (upstream 1.21 `models.c`, DJTOMATO's `engine_unload`).
6. **On-console self-checks plus autotune**: GPU self-test (16384 values, 4 dispatches), Maple's kernel checks, and `swar tune` microbenchmarks that pick a kernel variant per matrix shape and batch (visible in [issue 18](https://github.com/leonardo-alegria/garlic-llm/issues/18)'s log). Variant choice can differ per console and changes float rounding (bemor's note).
7. **Profiler**: GPU timestamps after each stage on every 64th token; this is how the Maple 8.7 ms/token figure exists.
8. **Serving layer unchanged**: OpenAI API, raw-token protocol, prefix snapshots (DeltaNet state 50.25 MiB for the 9B; Maple rings), UDP discovery.

Observed hazards that the process did not catch: v1.21 launch failure on several consoles (cause unknown); per-wave multi-row loops giving wrong rows; LDS128 garbage; MTP head acceptance after a fine-tune.

---

## Boundary: take / adapt / leave

| Donor | Take | Adapt | Leave |
|---|---|---|---|
| **leonardo-alegria/garlic-llm** (GPL-3.0) | Compile flags and hardware rules ([gpu.py L178-L183](https://github.com/leonardo-alegria/garlic-llm/blob/e8263d9cea086297d826092b668d5c86a89a793a/pc/gpu.py#L178-L183)); PM4 dispatch and kernel-descriptor mechanism; wave64 reduction idioms; swar-tune pattern; MTP head and verification structure; model.idx and converter conventions | Qwen3.5 DeltaNet/attention kernels to 27B shapes (GQ_MAX 6, 64-bit layer mask, 5120 hidden, 48 heads); Orbis memory ("Garlic" WC memory) to Linux write-combined buffers; cache from 4-bit TurboQuant to the owner's FP16 KV (not allowed to quantize) | Orbis UI, fonts, voice, MicroPython, GNM submission calls; Q4/Q3 weight formats (our weights are Bonsai's published codec) |
| **Fanom2813** (Maple, server) | Ternary matvec structure (`mv_t1`: tile-interleaved rows, per-wave rows, swizzle reduction), the exact-repack converter pattern, NumPy ref + converter checker, profiler, kernel self-check at start, `ATTN_WINDOW` sliding ring, `mv_q4k`, prefix-snapshot idea | TQ1_0 decode (`*3 >> 8` trit) to Bonsai PTQ1_0 (UNKNOWN layout; other parts of the study) and to 64-row tiles at Bonsai shapes; MoE router/top-k not needed for dense Bonsai 27B but needed for Ornith 35B-A3B | `/v1/raw` Orbis server, Mac app, Python proxy, UDP discovery as shipped; 16K cap reasoning (Orbis memory) |
| **DJTOMATO PR 24** | Model-folder switching and `engine_unload` pattern; Neo detection idea (Orbis only) | 2-slot prefix caching idea for Linux runtime | Whole PR as a base (10k lines, open, unmerged, includes TTS/task queue); Neo mode (Orbis) |
| **bemor187** | `cluster_plan.py` size/shape planner, the shape-limit list (1.2), `layer_mask.h` test | Pipeline sharding only as a later option; the planner as a pre-flight for Bonsai 27B | Cluster protocol, abliterated 9B (not our model), any speed number (unrun) |
| **NickLabs** | NumPy-only converter structure, byte-identical `model.idx` check, size/shape gate | Gate budget from 4.6 GB to the measured Linux limit | Hub, Docker launcher, Ollama emulation, multi-console scheduling |
| paultm, germanf, sacksso, tails1154 | Nothing for inference | none | All (app/agent/voice layers); sacksso and paultm are valuable only as proof that agent-built C layers pass host tests |
| **Scottcjn ps4-rocm / benchmarks** | `pm4bridge` (clang gfx701 kernels on KFD PM4 queues), the WC-vs-cached memory finding (18 vs 167-176 GB/s) and the method (`t_vrambw`), KFD patches 0001-0005 as the starting point for Linux compute, `vkbisect`, Bonsai-9B Vulkan numbers as the Linux baseline | Linux GPU memory ceiling investigation on a CUH-1000 (not Pro); use USWC BOs for weights | Mesa/ROCm AQL route (blocked by MEC firmware), Vulkan as the production path, Pro-specific numbers as base predictions; cluster/miner tooling |
| JUPI | Failing-op methodology (481/481 mat-vec vs 8/8 mat-mul) | as diagnostic control | Its 0.6B rates |
| FelipeSales18 | Matched GPU/CPU manifest methodology | for the control runs | Model, rates, restart practice |
| helloitu/aether-llm and GoldenSend | GGML-hook seam idea; bitwise-equal receipts format | none | F32 expansion cache; unreleased kernel |
| PS4LM | CPU-baseline numbers on Orbis | none | Whole project |
| PS4-OpenGNM / vulkan-ps4 / PS5LM | none | none | Orbis-side or PS5; not on the Linux path |

## What this means for sequence

Dependencies and gates only.

1. **Linux GPU-visible memory ceiling before any model-size plan.** The only Linux figure found is 3.9 GiB GTT + 128 MiB VRAM on a Pro (UNKNOWN on CUH-1000 and whether it is tunable by amdgpu/TTM parameters). Bonsai-2-9B PTQ1_0 (1.86 GiB) and any 9B stage fit; Bonsai 2.5 27B (~7 GB) does not unless this is resolved. Measure on the borrowed Slim first, then on the CUH-1000.
2. **Write-combined weight placement before any kernel benchmark.** Cached memory reads 18 GB/s versus ~167-176 GB/s write-combined on the Pro (`pm4bridge`); any bandwidth figure taken on cached memory is meaningless. Reproduce this split on gfx7 base hardware before trusting a tok/s.
3. **Own dispatch path on Linux (pm4bridge-style) before porting Garlic kernels.** It must carry the two clang flags and refuse scratch-needing kernels; its dispatch latency (7.6-10.7 us) fixes the per-layer dispatch budget (Maple's 24 x ~12 dispatches per token suggests it matters).
4. **Stage 1 (Garlic Qwen3.5-9B on Linux) precedes stage 2 (Bonsai-2-9B)**, because only then is "platform changed, codec constant" a one-variable step. Bonsai-9B's graph equals Garlic's (same base, HF config identical to Ornith's and Qwen3.5-9B's text fields); only the weight codec kernel changes.
5. **PTQ1_0 matvec microbenchmark precedes full Bonsai-9B integration.** The Maple evidence (41 GB/s, not 85) says a ternary kernel can sit at half Garlic's dense-Q4 efficiency; the benchmark decides which end (INFERRED 20 vs 42 tok/s) applies. It needs PTQ1_0's exact layout from the other parts of the study.
6. **Ornith-1.5-9B after Bonsai-9B**: same graph; plugin test. Using Garlic's converter requantizes (owner choice, flagged); the unrequantized route needs Q4_K (and possibly Q6_K) matvec, with `mv_q4k` as donor. Ornith-1.5-35B-A3B needs the Maple MoE path and its Q4 file is far above 7 GB: exclude unless a published quant fits.
7. **Bonsai 2.5 27B last**, gated on: (a) the 7 GB memory gate above; (b) `GQ_MAX 6` attention variant, 64-bit layer mask, 5120/48-head DeltaNet checks (bemor's list, untested); (c) a Hadamard operator, for which no donor exists; (d) exact FP16-KV and FP32-state memory ledger at 16K (Garlic's 4-bit KV and 256 MiB MTP block do not carry over); (e) a decision on embedding/output rows (each 278 MB in the header: Garlic keeps embeddings on disk).
8. **Sustained-load testing is an independent gate**: no source reports duty cycles; the only signs are a Pro fan ramp (anecdote) and Linux long-run GPU timeouts (Felipe). Define burn-in length and temperature logging before claiming "sustain".
9. **Numerical reference before speed**: every donor that worked had a NumPy reference first (steps 3 and 6 of section 5). The reference for Bonsai (including Hadamard) must precede kernel tuning.

## Unknowns and what settles each

- Does Linux expose more than ~3.9 GiB to the GPU on a CUH-1000? Check `amdgpu.gttsize`/TTM limits, `mem_info_gtt_total`, on the Slim and a CUH-1000.
- Does a base-console 9B-class CPU number differ materially (1.6 vs 2.1 GHz)? One `llama-bench` run of the same Bonsai file on a CUH-1000 with the GPU hidden.
- Maple 104 tok/s on a base console, independent: reproduce with the published GGUF and Fanom's tree on Orbis, or a Linux port of `mv_t1`.
- No-MTP 21 tok/s independently: run Garlic with the MTP file absent on any console.
- Cause of v1.21's `CE-41839-5`: unresolved upstream.
- Contents of the paid 147-page guide and the Reddit threads (not fetchable here).
- Whether Scottcjn's patched Mesa (not yet in the repo) and KFD patches reproduce: one independent boot on a Slim with the same artifacts.
