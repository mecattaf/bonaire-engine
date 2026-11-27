> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Theoretical limits and workload sweet spots for headless NixOS PS4 inference

27 November 2026. Target: two permanent first-generation 8 GB PS4s with 500 GB drives, one Japanese and one European, running headless NixOS over Ethernet to the NixOS gateway. A friend's Slim is the prototype. Orbis may remain installed but inactive during Linux inference; disk wiping is not required. Garlic supplies implementation evidence and methodology, rather than a restriction on the deployed runtime.

**REPORTED:** The established implementation baseline is Parakeet for speech recognition, Qwen3.5-9B with Garlic's mixed Q3/Q4 representation, and the approximately 20B-total/1B-active Maple MoE. The word “ouverture” in the request is not a verified model identity; Maple is the identified 20B-A1B implementation. Bonsai 2.5 must retain its published PTQ1_0 weights, FP16 attention cache and FP32 recurrent-state baseline. Further model or cache quantization is outside the proposed path.

Evidence convention: **MEASURED** means inspected source, metadata or independently reproduced arithmetic. **REPORTED** means a publisher or implementer states a result. **INFERRED** means a conditional engineering conclusion. No model, benchmark, build, console command or runtime experiment ran in this lane. Numerical tables below describe explicitly stated models of the hardware, not predicted PS4 benchmarks.

## The physical envelope and the software envelope

**REPORTED:** Sony specifies an 8 GB unified GDDR5 pool, 176 GB/s aggregate memory bandwidth, and a GPU rated at 1.84 TFLOPS. Those are nominal hardware figures. They are not simultaneously guaranteed sustained bandwidth and compute throughput for a particular shader. The GPU has no modern Strix Halo matrix engine; the qualified GFX7 path uses packed storage and scalar FP32 arithmetic where required. [Sony hardware specification](https://sonyinteractive.com/en/press-releases/2013/sony-computer-entertainment-inc-introduces-playstation4-ps4/), [RADV GFX7 features](https://gitlab.freedesktop.org/mesa/mesa/-/blob/5d2dc4560112d2ddd9c2315141d1155473b1ef2f/src/amd/vulkan/radv_physical_device.c#L1068).

**MEASURED:** The inspected Linux loader maps approximately 8174.039 MiB ordinary physical memory before the static VRAM carveout. A 128 MiB carveout leaves 8046.039 MiB for ordinary Linux allocations before kernel/runtime use; 32 MiB leaves 8142.039 MiB. GPU GTT pages come from this same physical GDDR5. Static VRAM, GTT and system RAM cannot be counted as three independent pools. [Loader map](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L91).

**MEASURED / INFERRED:** Linux can expose that memory while the GPU still sees a smaller software budget. TTM defaults to approximately half of ordinary RAM, and RADV's default APU heap presentation can split the reported budget. Raising a backing-page ceiling or exposing a unified heap changes allocation policy, not physical capacity. It must still leave room for the kernel, network, driver, scratch and loading peaks. The companion Linux report identifies `ttm.pages_limit`, unified APU heap presentation and bounded-loading controls for qualification. [TTM default](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/ttm/ttm_device.c#L88), [RADV heap construction](https://gitlab.freedesktop.org/mesa/mesa/-/blob/5d2dc4560112d2ddd9c2315141d1155473b1ef2f/src/amd/vulkan/radv_physical_device.c#L453).

**INFERRED:** There is no parameter-count ceiling such as “9B maximum.” Capacity is the sum of actual stored representations and live state. Conversely, putting 16 GB into two consoles does not create one 16 GB GPU: either each node runs an independent model, or an explicit distributed runtime must partition computation and state.

## Count stored bytes and active bytes separately

**MEASURED:** The following quantities refer to identified artifacts and source layouts:

| Implementation | Resident model quantity | Approximate weight bytes read in an ordinary one-token decode sweep |
| --- | --- | --- |
| Garlic Qwen3.5-9B | 3880.148 MiB GPU weights; input embedding rows remain on disk, with a small cache | 4,068,630,528 bytes, plus an embedding row; excludes extra MTP passes |
| Bonsai 2.5 27B PTQ1_0 | 5705.561 MiB complete tensor payload, including input embedding and full output head | About 5,704,595,456 bytes after excluding the 265.234 MiB input table, plus one input row |
| Maple converted by Fanom | About 4129.953 MiB compute weights after the converter's router cast; input embeddings separate | About 381,108,224 bytes for selected experts, attention/router/norms and full output head |

Sources: [Qwen index](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/assets_9b/model.idx), [Bonsai published files](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF), [Maple pinned GGUF](https://huggingface.co/deepgrove/maple-preview-GGUF/tree/f5466f918e0c50cdb9d4d47a6f35813509a42a30), [Maple conversion](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py#L140).

**MEASURED:** The Qwen format is a mixture, not a literal 3.5-bit average. Its Q3 matrix blocks store 3.5 bits per element including scales, while Q4 blocks store 4.5. The represented whole weight file is about 4.14 stored bits per element after scale/norm overhead. Calling it Garlic's mixed Q3/Q4 recipe is clearer than turning “3.5” into a claimed whole-model bitrate. Qwen3.5 is also the model generation name.

**MEASURED:** The checked-in Qwen output head retains every valid tokenizer ID through its frequency-order map. Its padded row count is not evidence of pruning to the SWAR scratch cutoff; the MTP draft uses a smaller frequent-row table while the target verifier uses the full valid vocabulary. The traffic figure above comes from the actual resident index, rather than a guessed shortened head. [Converter and output mapping](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py).

**MEASURED:** Maple stores 256 experts but selects eight per layer. The selected-expert tensors account for approximately 127.4 MB per token, while its full Q4_K output head adds approximately 175.0 MB and attention/router/norm tensors add the rest. The head is around 46% of the converted active-weight byte count. “1B active times 1.58 bits” misses the mixed formats and always-active tensors. The converter also casts F32 routers to F16, saving 24 MiB versus simply subtracting embeddings from the original GGUF. Earlier 4153.953 MiB raw-GGUF subtotals need that distinction; the estimate above reflects the converter. Alignment can add a small amount.

**INFERRED:** For dense models, almost all matrix weights must be consumed for each ordinary decode step. For MoE, all experts require storage but only selected experts contribute to that step's weight traffic. Prefill, batching and speculation can reuse weights across several queries, changing bytes per emitted token. A single-sweep model must not be treated as a universal limit on speculative throughput.

## A bandwidth sensitivity table rather than a speed prediction

Under the explicitly assumed ordinary one-token weight-streaming regime:

`decode rate from weights alone = effective weight bandwidth / active weight bytes per step`.

The effective bandwidth is an unknown to measure on the actual GTT/VRAM mapping and kernel. The following are **INFERRED arithmetic scenarios**. They omit KV reads, recurrent-state traffic, activation work, unpacking, Hadamard transforms, dispatch and synchronization; the last column uses the nominal memory-interface number.

| Active-weight sweep | If 20 GB/s | If 40 GB/s | If 80 GB/s | At nominal 176 GB/s |
| --- | ---: | ---: | ---: | ---: |
| Garlic mixed Qwen 9B | 4.9 steps/s | 9.8 | 19.7 | 43.3 |
| Published Bonsai 2.5 27B | 3.5 steps/s | 7.0 | 14.0 | 30.9 |
| Converted Maple selected path | 52.5 steps/s | 105.0 | 209.9 | 461.8 |

**REPORTED / INFERRED:** Fanom reports around 104 generated tokens/s for Maple at short depth and around 80 at 14K, with approximately 200 prompt tokens/s. The much larger weight-only nominal figure is a reminder that unpacking, shapes, dispatches and attention matter. It is not evidence that the implementation should reach 462 tokens/s. Likewise, Qwen's reported MTP-assisted rate cannot be divided into the ordinary single-token weight sweep as if each emitted token required a separate full pass. [Reported Maple and Qwen measurements](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/docs/SERVER.md).

**MEASURED / INFERRED:** Bonsai's FP16 KV must also be read during global attention. An optimistic one-read-per-element accounting at 16K adds about 1.074 GB per token, and reading/writing the 144 MiB recurrent matrix once adds about 0.302 GB. Adding these to the active weight sweep yields approximately 7.080 GB per step; nominal-bandwidth division becomes about 24.9 steps/s. At 32K it is about 8.154 GB and 21.6 steps/s. These remain conditional traffic models: real kernels can reread data, fuse work, share cache, and have separate arithmetic bottlenecks. No corresponding PS4 benchmark was run.

## Compute and prompt ingestion can become the limiting factors

**INFERRED:** The nominal machine balance is `1.84e12 / 176e9`, approximately 10.45 FP32 FLOPs per transferred byte. A common dense-equivalent workload estimate is two FLOPs per matrix parameter per token. It is useful for comparing conventional dot-product work, but not a rigorous hard limit for ternary algorithms: sign/add/group-scale methods and integer unpacking have different instruction counts. FP16 storage does not imply accelerated FP16 matrix arithmetic on this GPU.

**INFERRED calculation:** Excluding the input embedding lookup, Bonsai's ternary matrices represent roughly 25.6 billion active matrix elements, about 51.2 GFLOPs per token in dense-equivalent accounting before attention and other operations. Full-attention decode work grows approximately as `4 × full_layers × query_heads × head_dim × context`. For its 16 full layers, 24 query heads and D=256, that adds about 6.44 GFLOPs at 16K and 12.88 at 32K. At such low weight bitrates, quantized unpacking and arithmetic can matter as much as the memory interface. These are workload descriptors, not guaranteed instructions executed or output rates.

**MEASURED / INFERRED:** Garlic's Maple source explicitly includes stage profiling and experiments separating loads, arithmetic and dispatch setup. Its tiled rows, wave64 reductions and expert batching show the correct optimization process: measure the dominant stage, then change its layout or schedule while comparing numerical output. Optimizing only the advertised bandwidth misses the full head, small routers, reductions, synchronization and occupancy. [Stage profiler and kernel experiments](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_maple.inc#L60), [wave64 ternary implementation](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl#L29).

**INFERRED:** Prefill should use bounded matrix-matrix batches to amortize weight reads; batch size is a memory, occupancy and latency tradeoff. Full attention still has quadratic work in prompt length, even when tiled attention avoids quadratic score-buffer storage. Hybrid models reduce the number of full layers, not the need to process the supplied prompt. At the reported Maple 200 prompt tokens/s, an uncached 8K prompt represents about 40 seconds of ingestion before generation. A cached prefix is a different workload. Prefix stability is therefore central to an appliance serving repeated agent prompts.

## Memory and context at the required unchanged Bonsai precision

The primary baseline preserves PTQ1_0 weights, FP16 KV and FP32 recurrent state. For one sequence:

`live model state = 5705.5605 MiB weights +149.625 MiB recurrent/conv +context_tokens ×64 KiB`.

Add kernel/driver/process allocations, bounded prefill scratch, upload peaks and checkpoints. The baseline does not silently substitute a lower-precision cache.

| Total context | Model/state subtotal | Room below 8046.039 MiB ordinary RAM, before OS and scratch |
| ---: | ---: | ---: |
| 8K | 6367.186 MiB | 1678.854 MiB |
| 16K | 6879.186 MiB | 1166.854 MiB |
| 24K | 7391.186 MiB | 654.854 MiB |
| 32K | 7903.186 MiB | 142.854 MiB |
| 64K | 9951.186 MiB | Exceeds this resident physical envelope |

**MEASURED / INFERRED:** The 16K envelope is the strong initial target. The 16K-24K region can offer a useful capacity/latency balance if the complete runtime fits its measured overhead. 32K is a tighter exact-memory branch: keeping unchanged input embeddings on disk recovers about 265.234 MiB, giving about 408.088 MiB for OS/scratch in the 128 MiB-carveout scenario. A smaller carveout can recover another 64-96 MiB if stable. Neither establishes a successful fit without measuring loading and prefill peaks. [Model geometry and format](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF), [loader carveout](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/README.md#server-use-low-vram-payloads).

**INFERRED sensitivity example:** With a hypothetical combined kernel/driver/process/scratch reserve of 512 MiB, one full-resident sequence has room for roughly 26.9K total tokens. With a 1024 MiB reserve, roughly 18.7K. These are arithmetic capacities, not recommended context flags or measured NixOS overhead. They explain why budgeting actual allocations is more useful than a single guessed “system RAM” deduction.

**MEASURED / INFERRED:** A Bonsai hybrid-state checkpoint adds about 149.625 MiB. Two add approximately 299.25 MiB. A multi-slot server adds per-sequence recurrent state and attention storage as well. Two independent 16K sequences require about 8052.811 MiB for weights plus their basic FP16 KV/recurrent/conv alone, already over the 8046.039 MiB ordinary baseline before scratch. Thus dense Bonsai naturally favors one live long sequence per node, with deliberate checkpoint placement rather than unconstrained concurrency. Prefix-sharing can change this accounting only where the backend actually shares valid state.

**INFERRED:** A larger exact context remains possible through KV streaming, storage-backed checkpoints or distributed state, without changing cache precision. It pays transfer and synchronization costs and may change the numerical reduction order. It is a backend project, not proof of useful latency. At 64K, resident FP16 KV alone is 4 GiB, so no allocation flag can make that complete one-node resident configuration fit eight physical gigabytes.

## The emerging workload sweet spots

These are **INFERRED roles to qualify**, rather than performance guarantees:

| Workload | Why it matches the hardware | Principal constraint |
| --- | --- | --- |
| Bonsai 2.5 specialist, one long live sequence | Very low-bit published weights place a large dense graph within the physical memory envelope | Packed-format execution, full-memory GPU allocation, prefill and single-session state |
| Maple-style resident sparse expert model | Many compressed experts fit, while only selected experts execute per token | Whole-model residency, full output head, unpacking and routing/dispatch efficiency |
| Mixed Qwen specialist or repeated agent prefix | Existing implementation proves useful GPU math; smaller resident weight set leaves more room for state | Actual runtime/kernel port, speculative acceptance, long-prefix reuse |
| Parakeet speech appliance | Small quantized weights and bounded audio-window processing suit a dedicated service | Frontend/encoder work and latency per utterance, rather than token/s alone |
| Paired bounded speech services | Qwen audio GGML implementations have concrete component and codec accounting | Combined graph buffers, cache and real-time factor; qualify separately before coexistence |

**MEASURED / INFERRED:** Qwen's FP16 KV would grow at 32 KiB per token, half Bonsai's rate, plus approximately 50.25 MiB recurrent/conv state. Maple's six global layers grow at 12 KiB per token plus its sliding rings, about 20.25 MiB in the current implementation. Those geometries explain their wider context-capacity margin. Existing engine constants and useful task retention still need qualification; capacity alone does not make an arbitrary context length usable.

**INFERRED:** Batched dense decode can read shared weights once for several independent queries, increasing arithmetic intensity, but each query still needs its own live state. Bonsai's low-bit representation is already near the nominal compute/memory balance in dense-equivalent terms, so large-batch throughput gains cannot be assumed. MoE batches can select different experts, increasing the union of expert weights read. Two complete replicas often give a simpler concurrency benefit than forcing multiple long states into one console.

## Ethernet and two-node execution

**REPORTED / INFERRED:** Launch PS4 Ethernet is Gigabit: 1 Gbit/s is a nominal 125 MB/s before framing and protocol overhead. Faster router ports do not change the console link. Prompt text, token streams and audio are small relative to that rate; independent replicas behind the NixOS gateway should normally keep weights local. [Sony interfaces](https://sonyinteractive.com/en/press-releases/2013/playstation4-ps4-launches-november-15-in-north-america-november-29-in-europe-and-latin-america/).

**INFERRED arithmetic:** A Bonsai hidden vector of 5120 FP32 values is 20 KiB. A two-stage layer pipeline crossing once per token needs about 0.82 MB/s at 40 tokens/s, plus a tiny sampled-token return. Serialization alone is about 164 microseconds at nominal line rate; request, kernel and synchronization latency comes on top. Therefore capacity-oriented layer splitting is not automatically bandwidth-prohibitive. It also does not automatically accelerate one prompt: both stages remain sequential along that prompt's critical path, with network overhead added.

**INFERRED:** Layer splitting across two nodes can make a larger unchanged-precision context fit by dividing weights and caches. A simple balanced split of the 64K Bonsai live tensors is around 5 GiB per node before scratch/OS, a meaningful capacity envelope. No currently qualified PS4 distributed Bonsai runtime follows from this arithmetic. Pipelining several independent sequences can overlap stages, while a single sequence cannot overlap causally dependent stages in the same way.

**INFERRED arithmetic:** At 32K prefill, crossing that same boundary for every prompt token transfers about 640 MiB of FP32 activations, approximately 5.37 seconds of nominal-link serialization before overlap. Tensor parallelism is a different communication pattern: two 20 KiB transfers per layer across 64 layers at 40 tokens/s would already approach 105 MB/s, before overhead and extra collectives. This illustrates why one or two pipeline boundaries and per-layer collectives should not be discussed as equivalent Ethernet costs.

**INFERRED:** For the permanent pair, independent specialized nodes or two replicas are the immediate sweet spot. A distributed model is an explicit capacity/long-context option, with its own model-state correctness, protocol and recovery work. It should not be mistaken for the existing community hubs' independent-console routing.

## What the 500 GB drives contribute

**INFERRED:** The drives are useful appliance storage for a pinned NixOS system, several published model artifacts, conversion outputs, voices, bounded audio jobs, logs and exact prefix checkpoints. Keeping Orbis alongside NixOS consumes disk space, not an active Orbis application RAM reservation during Linux inference. Existing drives are not assumed to be SSDs.

**INFERRED arithmetic:** A complete 5.994 GB Bonsai file transferred at nominal Gigabit line rate takes at least about 48 seconds; actual loading also depends on disk and conversion/upload behavior. If a hypothetical storage path must fetch 0.5 GiB of evicted dense weights or KV every decode token at 100 MB/s, those reads alone take about 5.37 seconds per token. This is a transfer model, not a measured HDD rate. Paging can make an exact job possible while still being unsuitable for interactive latency.

**MEASURED / INFERRED:** Input embedding streaming is a much better-shaped exact-memory tradeoff than dense output-head streaming. Bonsai PTQ1_0 input rows are about 1120 bytes each; the entire 265.234 MiB table need not be read for every generated token. Bandwidth is small, but random-read latency and warm row-cache behavior matter, particularly during cold prefill on an HDD. The output head must project against the full vocabulary every generated step. [Existing input-row streaming design](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L606).

**INFERRED:** Exact checkpoints stored on disk or on the separate gateway can reduce repeated prompt work without changing model precision. They do not enlarge the live attention window by themselves. Hybrid recurrent state, attention prefixes, tokenizer/template identity, graph revision and sampling history must match before a restored prefix is valid.

## Unknowns and proposed defaults

- Effective GPU bandwidth through the chosen Linux allocation type is unmeasured. Default: retain the sensitivity scenarios and measure copy, packed GEMV, Hadamard, attention and full decode separately.
- Kernel/driver/runtime/scratch reserves are unmeasured on the prototype Slim and permanent launch units. Default: published Bonsai 2.5 with one live sequence, FP16 KV and FP32 state; measure 16K first, then 24K/32K memory engineering without requantization or truncation.
- The Maple router cast and Qwen block-scale overhead show why a converter's exact output matters. Default: record tensor-by-tensor stored/resident/active bytes and numerical changes, not only a quantization label.
- Speech latency and combined residency are unqualified. Default: use Parakeet's existing implementation as a baseline and assess newer audio runtimes by complete pipeline latency/quality, including codecs.
- Distributed execution remains an explicit research branch. Default: independent Ethernet appliances and stable gateway routing first, with exact-precision sharding considered only for a capacity or context requirement.
- The Slim can establish software procedure but not every launch-model performance or reliability fact. Default: repeat the final memory, feature, throughput and recovery checks on each permanent console.
