# Bonsai 2.5 / Qwen3.8-derived 27B source slice

This model is an explicit Bonaire target alongside Garlic feature parity.
It is not the 9B control with different weights: it has 64 layers, hidden
5120, FFN 17408, 24 query / 4 KV heads, 16 key / 48 value recurrent heads,
untied 248320-row embedding/output tables and five independent H1024 blocks
across each hidden vector. The actual GGUF architecture is `qwen35`.

`plan.py` binds the exact pinned PTQ1_0/PQ2_0 source identities and archived
GGUF headers, checks every one of the 851 tensor names/shapes/codecs, and
emits typed per-layer bindings plus explicit placement/capacity arithmetic.
It reuses the existing descriptor/convention importer and performs no tensor
conversion or graph dispatch. No inference readiness or package gate changes.

The 16K floor retains FP16 K/V (1 GiB), FP32 DeltaNet state (144 MiB), and
FP32 convolution state (5,898,240 bytes). Both 5.98 GB PTQ and 7.24 GB PQ2
payloads exceed the live console's combined GTT/VRAM mapping before states.
That is a limit of full GPU residency in the measured Linux map, not a proof
that the original PS4 can never evaluate this model.

The first configuration candidate is native kernel capacity configuration,
not a new streaming runtime. The exact running-kernel source snapshots GTT
from the TTM page limit at GPU initialization. The additional
`native-gtt6g-capacity.json` evaluates a **hypothetical** 6 GiB usable GTT map
while retaining current physical RAM/VRAM, 16K and all reserves. PTQ's full
resident geometry fits that arithmetic; PQ2 does not. This needs an attended
boot and actual usable-map/MemAvailable/admission measurements. No parameter
is changed, and a 6 GiB parameter value is not proof of 6 GiB usable GTT.
The current live result remains non-fitting. Root's source-bound kernel
capacity note records the exact native parameter contract; no boot changes
are part of this unattended build.

The planner also evaluates two **unimplemented** alternatives: retain the
full cold weight bank in host RAM and move bounded tiles through GPU slots,
or keep weights file-backed with bounded cache/staging. It places fourteen
per-attention-layer FP16 KV buffers (896 MiB) in VRAM, preserving the existing
64 MiB VRAM reserve, 432 MiB OS reserve, and a separate 32 MiB
host metadata/control reserve. PTQ's 64 MiB double-buffered host
bank plan has positive arithmetic margin; PQ2's full host bank does not.
File-backed plans have capacity margin for both. These do not prove actual
allocation, transfer performance, checksums on reused slots, kernel tile
bindings, whole-model numerics or PS4 thermal behavior. A file-backed plan
still computes the complete model on one console; external storage is not a
second inference device. No re-quantization, compressed KV or lower context.

`io.py` is a bounded CPU consumer for each original variant. It reads PTQ
Bonaire tiles or unchanged PQ2 source blocks directly, applies source H1024
embedding inverse/final-head transforms, and retains the complete output
vocabulary without aliasing its separate embedding table. `verify_io.py`
checks actual prepared/source embedding rows and complete heads against an
independent pinned Prism C dequantizer, ordered F32 butterflies, a dense
FP64 Walsh matrix and source final-norm bytes. The protocol is frozen in
`protocol.json`; a pass remains external-input CPU I/O evidence, not a
64-layer graph, MTP, GPU inference or device/performance qualification.

The new PQ2 oracle function is verbatim from PrismML-Eng/llama.cpp
`43f31f400c66dd44ce52a044119db77c271fed06`, `ggml/src/ggml-quants.c`, under
MIT, with the original published 34-byte block ABI. It includes the existing
pinned PTQ oracle and its IEEE-half conversion. Preserve
`references/prism/LICENSE.llama.cpp`. No model weights are committed.

Run the CPU fixture on compute under `runtime-test`, never on NAS. The
following assumes the exact published sources and prepared artifacts are
already present. Run `python3 engines/bonsai27b/build_oracle.py --out
/absolute/new-oracle.so` inside the same isolated compute shell. It verifies
the verbatim pinned PQ2 function and records compiler/source/binary identities
with `-O2 -fPIC -shared -ffp-contract=off -fno-fast-math -lm`. Then run:

```sh
python3 engines/bonsai27b/verify_io.py \
  --model /absolute/source.gguf --inventory packages/inventories/bonsai-27b.json \
  --prepared /absolute/bonsai-2.5-27b-ptq --oracle /absolute/oracle.so \
  --out /absolute/new-results-directory
```

The PQ2 case uses `bonsai-27b-pq2.json` and its own exact source/preparation.
The planner CLI takes `--inventory`, `--header` and a new `--out` directory.
