# Pack of Pups text graph

The [single-stream HIP lab](../../references/loyal_gpu/step.py) runs a complete unpadded text step using the published [Pack of Pups v2](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) files. The [native C graph](../../engines/loyal/bonaire/graph.c) emits the corresponding BNE calls. The Linux VM adaptations are for Bonaire. Strix runs separately compiled gfx1151 wave64 modules. No PS4 inference speed or 16K console qualification follows from this lab.

## Data flow

1. Read the selected 2,080-byte embedding row. Broadcast it into four residual streams. The host computes the RoPE table and hashes the last two or three token IDs for the 16 Engram lookups. Each lookup fits a single 4 KiB page in the verified layout. The [state kernels](../loyal-graph-state/state.cl) consume a 512-byte packet with original trits, phases and FP16 scales in layer 1.
2. Run the hyper-connection mixer before both blocks of each layer. The [projection kernels](projection.cl) unpack the published U8 codes with zero point 127 and one FP16 scale per 128 values, rounding each reconstructed weight to BF16 before the FP32 dot. Router, injection and recurrent projections read their native BF16 planes. Outputs stay FP32.
3. Thirty layers update FP32 recurrent state. Ten full-attention layers append FP16 K and V in position order. With indexing enabled, the 640-channel projection goes to the [host selector](../../engines/loyal/index.c). It retains pooled FP32 index keys and selects up to 512 complete groups of four plus the unfinished tail. The [GPU gather](../loyal-graph-index/index.cl) scores ascending positions, accumulates 64-position partials, then merges at a common maximum. Every position through 2,051 is visible. At 2,052, four positions drop out for the first time.
4. The GPU computes all 256 router scores, selects eight ordered IDs and normalizes their weights. The host validates the route before the native C cache changes its mappings. The lab permits up to 1,958 GPU-visible slots and 3,625 host slots with four readers. It launches the independent shared branch before staging routed misses. [Expert kernels](../loyal/README.md) read original packed values, with [SiLU and the second transform fused](../loyal-fused/fused.cl). The output updates all four streams.
5. The final mixer and full 248,320-row language head run when scores are requested. For the recall probe, earlier prefill positions skip these six dispatches while every layer still updates state. Each skipped head avoids a logical 516,505,600-byte scan.

The lab hashes all donor files at startup and keeps CPU mappings, HIP allocations and the verifier's expanded weights in a Strix process. Process memory use does not measure the native console footprint. The short CPU oracle compares the packed expression with activation-side transforms. The publisher's separately materialized BF16 export can differ after rounding.

## ABI

The [manifest generator](../../engines/loyal/bonaire/generate_manifest.py) reparses the seven canonical PKRNs, checks source hashes, reproduces the Linux VM literal edits and emits ABI pins for 29 symbols. The [C loader](../../engines/loyal/bonaire/bindings.c) accepts only the pinned Linux VM bytes. One 40,960-byte code BO holds 37,080 text bytes with 256-byte alignment between bundles. Every launch uses a 1D grid. Buffer identities, extents and visibility remain the graph owner's responsibility.

| Path | Symbols executed | Calls per complete scored token | Context cap |
| --- | ---: | ---: | ---: |
| Dense attention, comparison only | 25 | 1,396 | 2,048 |
| Indexed attention | 26 | 1,416 | 16,384 |

Both paths use the fused transform. The standalone SiLU kernel remains available for isolated comparisons. The grouped score and multi-position projection probes under the lab directories have no BNE bindings.

## Reproduce on Strix

Use the pinned GPU lab environment in an isolated compute-host checkout. Provide a verified donor directory as `SOURCE`, previously prepared `BANK` and `PAGES` directories, and a scratch `LAB` directory under /tmp. Fresh preparation uses `python3 -m engines.loyal.prepare "$SOURCE" "$BANK"` and `python3 -m engines.loyal.engram "$SOURCE" "$PAGES"` with absent output directories. Both check lossless round trips. Tokenizer bindings are needed for recall only.

Run these commands on the compute host inside `~/.local/bin/runtime-test --allow-gpu /dev/dri/renderD128 --` with the selected HIP device available. Keep CPU pools bounded.

```bash
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 BONAIRE_LOYAL_THREADS=2
export BONAIRE_LOYAL_CLANG="$(command -v clang)"
for pair in loyal/pups loyal-activation/activation loyal-fused/fused loyal-router/router \
            loyal-graph/projection loyal-graph-state/state loyal-graph-index/index
do
    python3 tools/compile/compile_lab.py "kernels/$pair.cl" --out "$LAB/${pair%/*}"
done
python3 -m references.loyal_gpu.projection "$SOURCE" "$LAB"
python3 -m references.loyal_gpu.index "$LAB"
FIXTURES=qualification/evidence/2026-12-21/loyal
python3 -m references.loyal_gpu.check "$SOURCE" "$BANK" "$PAGES" "$LAB" "$FIXTURES/coding.json" --generate 4
python3 -m references.loyal_gpu.check "$SOURCE" "$BANK" "$PAGES" "$LAB" "$FIXTURES/coding.json" --generate 4 --indexed
python3 -m references.loyal_gpu.check "$SOURCE" "$BANK" "$PAGES" "$LAB" "$FIXTURES/review.json" --indexed
python3 -m references.loyal_gpu.recall "$SOURCE" "$BANK" "$PAGES" "$LAB" --length 2112
python3 -m references.loyal_gpu.recall "$SOURCE" "$BANK" "$PAGES" "$LAB" --length 16378 --steps 6
```

## Evidence

[Projection checks](lab/receipt.json) cover 24 real matrices, including the full head, and three exact input rows. The [sparse gather](../loyal-graph-index/lab/receipt.json) matches the FP64 calculation within 1e-10 normalized mean squared error for all 15 synthetic context sizes. Its IDs match the NumPy selection for those inputs.

The [2,112-token](../loyal-graph-state/lab/recall2112.json) and [16,378-token](../loyal-graph-state/lab/recall16378.json) prompts both returned the six requested digits `728491`. The latter consumed all 16,384 positions and reached 143,330 sparse selections across ten layers. It was limited to six generated tokens. Both prompts repeat the same filler around one key. This checks first-position retention on a single synthetic pattern. It leaves broad retrieval quality, cold I/O and deployment throughput open.

See [GPU donor measurements](../../docs/PUPS-DONORS-GPU.md) for limitations, launch counts and transfer candidates.
