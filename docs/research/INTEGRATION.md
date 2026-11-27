> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 inference appliances and the NixOS gateway

Research date: 27 November 2026.

**REPORTED, Tom's requirements:** Two 500 GB first-generation PS4s at home, one Japanese and one European, will be permanent NixOS fleet members serving inference over wired Ethernet through the BE550. The Slim available for testing belongs to a friend and is being prepared for that friend. Gaming is unnecessary; dual boot and retaining Orbis on disk are acceptable. NixOS owns the running inference environment and is mandatory on the PS4 nodes. The desired roster includes Bonsai 2.5 at its published precision, newer Qwen speech recognition and synthesis, and potentially typed decisions. Devices may specialize or run the same model concurrently for related prompt variants.

**INFERRED:** Treat each console as a network accelerator with a small, explicit model roster. The NixOS server owns client connections, request routing, credentials, queues, document storage, agent tools and user interfaces. Console resources go to model execution. The analogy to a Strix Halo NPU is useful for assigning roles; neither Gufo's HIP binaries nor FastFlowLM's NPU binaries thereby become PS4 compatible.

## Appliance and gateway responsibilities

| Component | Proposed responsibility | Reason |
| --- | --- | --- |
| NixOS server | Stable API address, model registry, bounded queues, routing, client authentication, metrics and retries | Keeps appliance failures and model changes behind one client contract |
| Permanent PS4 A | Bonsai 2.5 or another qualified model under NixOS | Gives the larger runner the whole measured memory budget |
| Permanent PS4 B | Speech/decision specialization or a second replica of the text model | Assign by measured workload needs and concurrency value |
| Friend's Slim | First image, kernel/driver and inference qualification, then the friend's own appliance | Its result must be requalified on the originals rather than assumed identical |
| Existing Strix coordinator | Reference execution for the newer Qwen audio models, weight conversion, training and numerical comparisons | Supplies a known reference while PS4 backends are developed |
| Existing harness or web UI | Runs beside its tools and files on the server | Avoids moving tool execution and UI dependencies onto a constrained console |

All rows above are **INFERRED** architecture choices. They create no services and assign no new scheduled work. A working single-console baseline should precede specialization of both appliances.

**INFERRED:** Ethernet is particularly suitable for a complete inference request: prompts, token streams and audio cross the network while weights stay with the executing device. This differs from splitting one model across consoles. A gateway routing requests to two independent devices does not pool their RAM, create a 16 GB accelerator or prove distributed model execution.

**INFERRED:** For prompt variants, keep the same qualified model resident on both permanent nodes and route independent requests concurrently. Preserve affinity for follow-up turns so each node can reuse its local prefix. Reusing one shared prefix across variants requires correct checkpoint/branch semantics for hybrid recurrent state; a generic load balancer does not provide that. Decision models are a separate typed API capability, not chat models forced to emit a label. The detailed implementation choices and source support are in [FLEET.md](FLEET.md).

## What Gufo contributes

**REPORTED:** Gufo deliberately targets Strix Halo's Radeon 8060S, `gfx1151`, and exposes text, embedding and audio capabilities over APIs. Its extensions contain model-specific native code and kernels, rather than only model names. That organization is a useful donor for a PS4 appliance roster, but its backend assumes a different GPU instruction set and execution environment. [Gufo architecture and supported platform](https://github.com/gufo-org/gufo/blob/main/README.md), [extension packaging](https://github.com/gufo-org/gufo/blob/main/docs/extensions.md).

**REPORTED:** The current Gufo implementation runs Qwen3-ASR 1.7B from BF16 safetensors. Its own page explicitly excludes the 0.6B checkpoint, forced alignment and audio GGUF files. Qwen3-TTS support is similarly specific: the 12 Hz 1.7B Base, CustomVoice and VoiceDesign variants, with the 0.6B, 25 Hz and GGUF variants excluded. Choosing a smaller checkpoint is therefore a backend implementation decision, not a launch flag on the existing engine. [ASR capabilities](https://github.com/gufo-org/gufo/blob/main/docs/models/qwen3-asr.md), [TTS variants](https://github.com/gufo-org/gufo/blob/main/docs/models/qwen3-tts.md).

**REPORTED:** Gufo's text EmbeddingGemma 2 service uses BF16 safetensors and documents multimodal embeddings. The published LFM3 extension includes text, vision, audio and typed decisions, with separate model projectors and interfaces. Those provide useful conversion, preprocessing and quality references. Their existence establishes support in those implementations, rather than automatic support in Garlic or every GGUF consumer. [EmbeddingGemma 2](https://github.com/gufo-org/gufo/blob/main/docs/models/embeddinggemma-2.md), [LFM3 extension](https://github.com/gufo-org/lfm3-gufo-extension/blob/main/README.md), [LFM3 audio](https://github.com/gufo-org/lfm3-gufo-extension/blob/main/docs/audio/README.md), [d1 decisions](https://github.com/gufo-org/lfm3-gufo-extension/blob/main/docs/d1/README.md).

**INFERRED:** For a later appliance library, retain a common server and model lifecycle while keeping each model's operators, quantization, preprocessing, tokenization and reference checks explicit. A shared Qwen brand does not make an audio encoder, vocoder or newer hybrid text architecture interchangeable with Garlic's Qwen3.5 decoder.

## What FastFlowLM contributes

**REPORTED:** FastFlowLM's model cards distinguish the original model's nominal context from the context supported by a particular engine. For example, its LFM3 card sets a 32K limit while Gufo's LFM3 text loader permits the model's native 262,144-token limit, without qualifying maximum-depth quality. FastFlowLM also documents failure cases for long prompts on its developer core backend. A model card's advertised context is consequently only one of the gates to a useful PS4 deployment. [LFM card](https://fastflowlm.com/docs/models/lfm/), [Qwen backend limits](https://fastflowlm.com/docs/models/qwen/), [Gufo LFM3 limits](https://github.com/gufo-org/lfm3-gufo-extension/blob/main/README.md).

**REPORTED:** The FastFlowLM d3 family answers typed choices, scores and yes/no questions rather than generating chat. Its d3-edge example has approximately 0.58 GiB of weights but substantially higher process memory at long input length. This is a good reminder to budget the whole engine and to distinguish a specialized decision appliance from an LLM. Its NPU measurements are not PS4 predictions. [Decision model interface and budgets](https://fastflowlm.com/docs/models/d3/).

## Open WebUI and DeepSeek Harness

**REPORTED:** Open WebUI accepts an OpenAI-compatible server under its admin Connections settings. A server without model discovery can still be used by entering model IDs manually. The inference URL must be reachable from the server hosting Open WebUI. [Official connection guide](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/starting-with-openai-compatible/).

**REPORTED:** DeepSeek Harness supports a Custom model API under Settings, Models, with an explicit API protocol, base URL and model list. Its OpenAI Chat Completions protocol is stored as `openai-completions`; it is distinct from OpenAI Responses and Anthropic Messages. Its documentation identifies two compatibility switches often needed by local gateways: `supportsDeveloperRole: false` and `maxTokensField: max_tokens`. Set them according to the selected gateway's actual accepted request shape. [Provider configuration](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/providers.md).

**INFERRED:** Point the client at the gateway's qualified route, such as `http://<nixos-server>:<gateway-port>/v1`. Keep a console's internal inference port separate from that client contract. The model ID, context budget and accepted capabilities must reflect the loaded backend. A route translating a tool-call format does not demonstrate that the underlying model reliably selects tools or follows an agent workflow.

**REPORTED:** The stock dsh web command defaults to loopback, and its server documentation makes host and origin admission part of the web composition. An example launch on an arbitrary address is not a complete remote setup. Keeping the existing harness host avoids making PS4 UI hosting a prerequisite for inference. [DSH launch behavior](https://github.com/deepseek-ai/deepseek-harness/blob/master/README.md), [web server behavior](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/web-server.md).

## Qualification before committing an appliance role

The following is an **INFERRED** sequence for later on-console work, rather than a claim that any tests ran:

1. Record both consoles' CUH labels, firmware, storage and successful exploit and boot path. Preserve a working software baseline while qualifying the other console.
2. Record native direct and flexible memory allocations, or Linux MemAvailable plus the actual GPU VRAM and GTT allocations. Capture the exact model artifact, revision, quantization and loaded bytes.
3. Establish short-prompt correctness against the Strix reference before optimizing. Compare token probabilities or logits where feasible, deterministic generation, and the exact chat template. For audio, compare preprocessing and intermediate tensors as well as final transcripts or waveforms.
4. Measure cold load, cold time to first token, prompt ingestion and decode separately. For 8K, 16K and 32K text requests, include the output-token reserve. Measure a repeated-prefix request and an edited-prefix request independently.
5. Qualify speech recognition by language, noise and recording length. Qualify speech synthesis by voice mode, time to first playable audio and real-time factor, including its codec. Test STT and TTS individually before testing concurrent service.
6. Exercise the gateway contract: model listing, streaming, cancellation, context overflow, queue pressure, tool calls where advertised, appliance loss, reconnect and gateway restart.
7. Measure sustained temperature, wall power, memory growth and restart behavior. A short decode headline is insufficient for an always-on server role.

**INFERRED:** Use measured end-to-end latency and task accuracy to assign the second console's role. If newer Qwen audio models cannot meet the desired latency or footprint on PS4, leave those services on the Strix coordinator and use both consoles for separately qualified text models or job throughput. The desired roster should remain a target that testing can change.

## Unknowns and proposed defaults

- Actual console firmware, exact CUH labels and installed storage health remain to be inventoried. Default: do not update firmware or erase storage during research.
- The NixOS gateway's actual existing implementation and address are not inferred from the BE550 topology. Default: reuse the existing server when implementation begins, adding only the backend adapters required by qualified PS4 services.
- STT/TTS language, voice and latency requirements remain unspecified. Default: use Tom's existing Qwen services and representative recordings as references, with short conversational utterances before batch throughput work.
- Model fit, headless allocation gains and unattended startup remain on-console measurements. Default: static source arithmetic is a lower-level feasibility input, with no throughput or appliance reliability claim attached.
