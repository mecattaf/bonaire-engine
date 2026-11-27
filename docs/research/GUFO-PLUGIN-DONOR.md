> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Gufo's extension contract as the PS4 donor

27 November 2026. Source audit only; no implementation, builds or model runs.

**Borrow the full extension concept from published Gufo `9faf2a84717aeb80930f9305f675f3c0c8dd3f40`, without transplanting its Strix numerical backend.** It already separates model providers from HTTP, scheduling, cache policy, budgets and diagnostics. The inspected local `12effe369662ac572cb100cd20157f56a74e2da0` lacks `include/gufo/ext/`; these are donor interfaces, not flags already present there. [Ownership and template](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/docs/writing-extensions.md).

## Actual interfaces and ownership

| Surface | Verified contract / PS4 implication |
|---|---|
| Registry | `Registry::BeginExtension`, `AddProvider`, `AddTextProvider`, `AddAsrProvider`, `AddTtsProvider`, `AddDecisionProvider`, plus embeddings/image/video. Generated `RegisterBuiltExtensions` calls explicit entries in deterministic order, without static initializers. Reuse the registry and manifest semantics |
| Provider metadata | `ProviderInfo` carries `id`, capability, artifact `keys`, `model_ids`, speculative modes, options, availability/reason, extension, `hardware_queues`, `uses_hip`. Capabilities are core-defined; extensions cannot invent arbitrary kinds |
| Text discovery | `TextProvider::probe(model_root)` or `probe_gguf(GgufReader)` is metadata-only/GPU-free; `create(TextRunnerOptions,error)` returns `shared_ptr<TextModelRunner>`. `accepts_unsized_tensors` lets a provider load codecs core cannot size, useful if Bonsai's PTQ reader needs this path |
| Text execution | `TextModelRunner` supplies `Descriptor`, `ResourceClaim`, `SupportedPlans`, tokenization/framing, `Prefill`, `SelectNext`, `Advance`, checkpoint position and continuation binding. Optional `DecodeStep`/`DecodeBatch`, cancellation, `Idle`, `PollDevice` and `DeviceUsable` cover lifecycle and health. `TextRunnerDescriptor` declares context, state ABI, supported features and a nonzero scheduling profile |
| Audio | `AsrProvider`/`TtsProvider` have probes, optional artifact resolvers and factories returning `unique_ptr` runners; options-aware factories take precedence. `AsrRunner::Transcribe` supports cancellation/text callbacks; live transcription and voice conversation are explicit optional capabilities. `TtsRunner::Synthesize` supports cancellation/audio callbacks and declares sample rate, conditioning, voices and concurrency |
| Decision | `DecisionProvider` has probe/resolver/factory; `DecisionRunner::Decide(json)` returns model-defined typed JSON. `Multimodal()` advertises media support; the host serializes calls. Do not substitute generic text generation for this contract |
| Host handle | `Host` is borrowed context plus logging callback; the caller outlives its use. It is **not** a ready-made GPU allocation/dispatch HAL. The PS4 BO/GPU-VA/fence layer remains device implementation behind providers |

Sources: [registry](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/include/gufo/ext/registry.hpp), [text callbacks](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/ext/text.hpp), [ASR](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/ext/asr.hpp), [TTS](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/ext/tts.hpp), [decision](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/ext/decision.hpp).

## Reuse the cache contract; replace its device implementation

Gufo owns retention/admission and serving-slot policy. The model supplies state interpretation and physical storage through `CreateComponentCacheResources`, `BindComponentState` and `ReconcileComponentState`. Generic `cache::Adapter` describes components/positions, compatibility identity, slot creation, captures, restores and validation. Append rows are immutable once published; private state copies whole. `MutationGuard` protects borrowed rows before overwrite/release. Failed restores latch failure and cannot become executable accidentally.

`ComponentCacheResources` already supplies owner lifetime, adapter, stream leases, capture allocation, staging and optional sharing/device-only-copy callbacks. `Stream::Synchronize` and completions define ordering/error propagation; different streams have no implicit ordering. Reuse these contracts, budget/resource claims and cache identity semantics. Implement DRM storage, transfers and completion beneath them. HIP `SessionState`, page mapping, default `DeviceProbe` and convenience transfer/cache helpers are **not** a Linux GCN backend. Do not inherit the 2 GiB prepared-backing or 32 GiB automatic RAM-cache defaults onto an 8 GiB machine. [Generic resources](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/cache/component_resources.hpp), [adapter lifecycle](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/cache/adapter.hpp).

For Bonsai, identity includes exact artifact/tokenizer/template, PTQ/basis/group ordering, layout/context/precision and state ABI. FP16 KV rows and FP32 recurrent/convolution state retain separate ownership and accounting. A cache API does not establish cross-device snapshot compatibility.

## Non-HIP is supported conceptually, with real integration limits

Manifest `serving.hip:false` generates `ProviderInfo::uses_hip=false`. Its documented purpose is a provider-owned GPU runtime without server HIP calls; text serving actually forwards this selection into load logging. **The inspected ASR/TTS selection only reads hardware queues, and HIP-enabled load-failure diagnostics still call HIP.** Thus this is a strong donor seam, not proof that every modality/error path is already runtime-neutral. Default the PS4 host to `ENGINE_ENABLE_HIP=OFF`, implement DRM device health, and audit those shared paths. The enabled HIP build explicitly requires gfx1151; changing that architecture string is not the PS4 port. [Non-HIP contract](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/include/gufo/ext/changes/0.3/provider-serving-hip.md), [actual serving paths](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/cli/serve/serve.cpp), [build restriction](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/CMakeLists.txt#L135).

Keep the fixed offline **Bonaire/gfx704** compiler manifest and raw `.text`/PKRN resource ABI. Providers bind symbolic tensor offsets to explicit GPU VAs, separately from CPU mappings. Neither the Gufo SDK nor a model manifest replaces that device layer. The independent eight-hour Linux/Qwen-control and Bonsai/lab tracks remain unchanged.

## Contribution and distribution

1. Copy the existing extension template. Supply `extension.json`/`extension.cmake`, unique provider/artifact IDs, precise GPU-free probes, factories, tested capabilities and model-owned numerical/state/preprocessing fixtures. Declare Linux/non-HIP requirements; keep probes available without a GPU.
2. Declare options/dependencies/exports, weight components and licenses. Pin sources; `models.lock.json` records installed file sizes/hashes. Record compiler/kernel and donor provenance. Gufo is MIT; preserve its notice, and record other code/weight licenses separately.
3. Initially compile pinned external extension directories into one Nix package using `extensions=[...]`/`GUFO_EXTENSION_DIRS`. Reuse generated registration, collision checks, unavailable-provider diagnostics and source revision/dirty reporting. This supports community contributions/cherry-picks without designing another SDK.

Dynamic modules already exist experimentally: `withExtensionModules`, installed SDK and three exports, `gufo_ext_module_build_id_v1`, `gufo_ext_module_manifest_v1`, `gufo_ext_module_register_v1`. They use C++ public types, **not a stable binary ABI**: exact host/toolchain/flags/API/dependency identities must match. Qualify PS4 static packaging first, then its SDK/module build. Actual API series is **0.3** in `api-series.json`; the guide's 0.2 prose is stale. Minor-series compatibility plus additive revision floors govern source rebuilding. [Build/version/provenance](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/docs/internal/extension-build.md), [Nix/module distribution](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/docs/extensions.md).

## Unknowns and proposed defaults

- Choose one host baseline explicitly; donor APIs are absent from inspected local HEAD. Default: lift the coherent extension contracts and preserve their names/version discipline.
- Non-HIP audio, failure diagnostics and DRM cache/device implementations need qualification. Default: HIP-off PS4 build, explicit capability failures and bounded memory budgets.
- Keep all model modules extensible; advertise only tested capabilities. Static Nix extensions first, matching-build dynamic modules later; no whole Strix backend transplant or new plugin framework.
