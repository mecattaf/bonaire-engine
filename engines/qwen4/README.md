# Qwen4Exp and Pups on a single local disk

Research status on 28 December 2026. **No PS4 execution or boot support in these experiments.** The CLI stays disabled. Results below use a Radeon 8060S under HIP and local NVMe on a development machine. The gfx704 work stops at compilation and ISA audit. No models are distributed.

## What to try first

Start with `disk_lab.py`. It reads only the main package and its index. The known prompt uses two positions per pass through the recurrent matrices. Decode uses one position and the original eight routed experts per layer. Store each expert once, either in ordinary RAM or a persistent mapped slot. Reserve eight transient GPU slots per record size and retire consumers before reusing them. Keep 8,192 checked Engram rows and 512 token embedding rows per sequence. Recreate all state on error or completion.

This design transfers the repeated use of packed weights from [Garlic's prompt kernels](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/shaders/prefill.h). The [hot expert report](https://gist.github.com/Cavemanmining/ec39cc29b95909b529c5740d15d53b1e) motivates ranking by past use. Here the expensive miss can require a disk read. Rank by exponentially decayed demand with an eight-position half-life, independently for each stride. Both CPU and GPU allocations count against one physical memory budget.

| Logical expert requests after the first prediction, GB | Code | Chat |
|---|---:|---:|
| 224 slots per stride, LRU, serial draft control | 95.15 | 90.27 |
| 216 persistent, 8 staging, 552 host slots per stride, serial draft control | 39.41 | 36.33 |
| Same residency with speculative verification | 41.14 | 39.37 |
| Main portion of the serial control with that residency | 36.92 | 33.57 |
| Paired prompt, main only, 248 persistent, 8 staging, 552 host per stride | 35.44 | 32.04 |

[Checked totals](../../qualification/evidence/2026-12-28/offline/disk-results.json) cover 255 feedback steps per case. Sizes use decimal GB. The changes above combine memory budget, policy and execution order. The last row uses 3,506,400,478 HIP buffer bytes plus 2,102,722,560 host expert bytes. The process, index, temporary copies, alignment, allocator, kernel and OS cost extra. Hardware mapping, synchronization, sustained cooling and safe recovery remain open. No transfer or token rate follows from these counts.

With indexed tables included, the last profile requested 139.20 and 125.87 MB per feedback step. The 95th percentiles reached 238.61 and 234.68 MB. Its payload through first prediction was 8.25 and 9.08 GB, excluding model header, catalog and tokenizer setup. These counts include requests the page cache may satisfy. They measure neither disk sectors nor head movement.

## Numerical boundary

* The [matching GGUF pair](https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF/tree/81a0b3d826fcfb27cdc3a04ee91df94218a451d7) has the filenames, sizes and expert geometry in the report. That report has no hashes. The local pins identify these specific files. Prompts are explicit substitutes in [text_lab.py](text_lab.py).
* Repack only the order of the expert planes. Reconstruct the entire original GGUF digest during preparation. Q4_K and Q6_K expert bytes, Q5_0 n-gram rows and scale bits stay intact. The 14,080,315,392-byte table supplies 16 rows of 88 bytes each. A row can span two verification leaves. Use FP16 KV and FP32 recurrent state.
* The main graph has 30 recurrent layers and ten attention layers. The draft uses layer 40 and its own indexer. A proposed second position can change convolution rings, history, attention frontiers and recurrent state. Save the overwritten slots, defer the second recurrent commit and truncate rejected frontiers. Immutable cache fills can survive rejection. Discard both graphs at termination. This test has no resumable session contract.
* Main-only and paired runs matched the HIP serial target's output IDs, committed main routes and all 510 feedback logit digests. Correct draft proposals were accepted on 116/138 code and 104/150 chat attempts. A final unpaired token is scalar. More disk demand can outweigh fewer repeated projections.
* Independent [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/e07f2c6cb5a89f7a6439f39656fc24d2ad80455e/src/models/qwen4exp.cpp) CPU comparison on fixed contexts gave the same first choice on 245/256 and 241/256 decisions. The greedy streams first differed at generated tokens 18 and 29. Sparse tie handling and index rounding can also differ on longer histories. The 16K allocation and seeded boundary tests do not establish quality at that length.
* [Restricted routing](bounded.py) and [expert omission](probe.py) are opt-in model experiments. They can change the answer. Keep them out of exact comparisons.

## Reproduce the local experiments

Use a fresh private staging directory on the compute host. Stage this checkout, an existing local build of llama.cpp at the revision above, the two licensed GGUFs and the pinned lab environment. Run in the isolated GPU test environment with only loopback, a trusted local toolchain and immutable input directories. Set `LLAMA` to the llama.cpp source directory, `LIB` to its built shared-library directory, `RAW` to the input directory and `WORK` to an empty local output folder. Do not copy model outputs into Git. The project runner and system services are unused.

```bash
set -eu
export PYTHONPATH=$PWD OPENBLAS_NUM_THREADS=1
python3 -B -m unittest discover -s tests -p test_qwen4.py
python3 -B -m unittest discover -s tests -p test_offline_files.py
for file in loyal-graph-state/state grouped/grouped transfer/transfer loyal-router/router loyal-graph/projection loyal-activation/activation qwen35/basics loyal-graph-index/index qwen-recurrent/recurrent qwen-attention/attention qwen-twin/twin qwen-mtp/draft qwen-subset/subset loyal-strip/strip loyal/pups loyal-fused/fused
do
  python3 -B tools/compile/compile_lab.py kernels/"$file".cl --out "$WORK/lab/${file%/*}"
done
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I "$LLAMA/include" -I "$LLAMA/ggml/include" \
  engines/qwen4/vocab.cpp -L "$LIB" -Wl,-rpath,"$LIB" -lllama -lggml -lggml-base -o "$WORK/vocab"
mkdir "$WORK/packed"
base=Qwen4-35B-A3B-Uncensored-Q4_K_M.gguf
cd "$WORK"
for kind in main draft
do
  name=$base
  if [ "$kind" = draft ]; then name=mtp-$base; fi
  python3 -B -m engines.qwen4.pack "$kind" packed/"$kind".bq4 --from-gguf "$RAW/$name"
  python3 -B -m engines.qwen4.integrity "$kind" packed/"$kind".bq4 packed/"$kind".bq4.index
done
python3 -B -m engines.qwen4.check_index packed
python3 -B -m engines.qwen4.text_lab packed paris --steps 16
for case_name in code chat paris
do
  n=256
  if [ "$case_name" = paris ]; then n=16; fi
  python3 -B -m engines.qwen4.disk_lab packed "$case_name" --steps "$n" > "$case_name-disk.json"
  mkdir "$case_name"
  python3 -B -c 'import json,sys; print(*json.load(open(sys.argv[1]))["prompt"],sep="\n")' \
      "$case_name-disk.json" > "$case_name/tokens.txt"
  python3 -B -m engines.qwen4.draft packed "$case_name/tokens.txt" "$case_name-mtp.u8" \
      --steps "$n" > "$case_name-mtp.json"
done
python3 -B -m engines.qwen4.compare_cache packed exclusive code chat paris
python3 -B -m engines.qwen4.check_disk . .
```

The check compares results only after generation. The serial comparison uses full-file admission. The disk profile checks the pinned header, index and each requested payload before use. Keep the files immutable throughout. [Local storage checks](../common/local_files.py) use the open descriptor, mount ID and sysfs path. The lab accepts PCIe NVMe and recognizes one recorded internal console bridge topology. Loop, mapper and network-backed inputs fail this filter. A recognized topology does not establish entitlement, filesystem health, boot independence or a read-only mount. Legacy Pups loaders assume trusted directories that stay unchanged after preflight. Tools, reference inputs and lab modules must also be staged locally. The independent CPU diagnostic `trace.cpp` uses llama.cpp's ordinary file loader.

[Kernel audit summary](../../qualification/evidence/2026-12-28/offline/builds.json) records 16 gfx704 bundles, 68 kernel entries including shared code and 36,492 audited instructions. For each file in the loop, build using `tools/compile/compile_bundle.py` with its own output directory and run `tools/compile/audit_bundle.py` on that directory's `kernels.bin` with pinned CLRX tools. The summary includes the cross-directory source dependencies. The HIP module hashes refer to a separate native Strix build.

## Pups experiments

[Grouped prompt execution](../../references/loyal_gpu/strip_graph.py) groups consumers only after computing the real routes. It preserves top-eight rank and keeps ticket lifetime separate from the optional [routing experiment](../../research/pups-routing/README.md). Enable the C strip path only in the lab with `LOYAL_STRIP_EXPERIMENT=1`. Replaying both legacy CPU cache reviews changed only provenance hashes. The original CLI behavior and console readiness checks remain intact.

Run `bash engines/engram/build.sh` with a GCC-compatible CC in a disposable checkout for both-format lookup checks and sanitizers. For the optional wider storage study, first copy `engines/engram/lookup.c` under `widened/engines/engram/` and apply `engines/engram/wide.patch` there with `patch -d widened -p1`. The usual implementation retains its 64-row cap.

## Additional exact cache trials

* Add `--promote` to the disk lab. An incoming expert can take the host slot of a hotter host hit that already has to be uploaded. Place the hot record in a freed persistent GPU slot. No device readback is needed. The 256-slot trials reduced upload volume by 25.2% on code and 23.0% on chat with identical expert reads.
* [Increase each device pool to 480 slots](../../qualification/evidence/2026-12-28/offline/large-cache.json) using `--slots 480`. With 552 host slots, this leaves 1,024 persistent records per size. HIP buffers rise to 4,359,679,198 bytes. A native implementation would require splitting placement across the GPU-visible regions, plus separate headroom for runtime buffers. Actual allocation on PS4 is unverified.
* [Add mixed eviction](../../qualification/evidence/2026-12-28/offline/mixed-cache.json) using `--slots 480 --mixed`. Combine short and long frequency history with layer order and promotion. Expert requests fall to 26.80 and 22.34 GB. Total checked payload including table reads averages 105.30 and 87.83 MB per feedback token. All committed routes and feedback logit digests still match. The coefficients are exploratory. Use the same slot count for a fair comparison.

The new test profile passes unittest discovery with 657 tests discovered, 28 skipped and zero failures in the Strix lab. Both Engram formats pass the host and sanitizer checks. A skipped case provides no new qualification.
