# Two dense image decoders for constrained GPU memory

[Local model labs](LOCAL-MODEL-LABS.md) · [Strix measurements](../qualification/evidence/2026-12-28/resident/images.json)

These tests pair an isolated CPU image frontend with packed GPU language projections. The command paths are research modules. They require a trusted local compute checkout and local files, a gfx1151 HIP device, and a private network namespace with only loopback. Keep the system's runtime isolation wrapper outside the namespace command. A gfx704 audit stops before device execution. No weight downloads, web access or console operations occur in the tests.

## Build and compare

Use the pinned GPU lab environment in the repository. Set LAB, NATIVE and AUDIT to fresh local output directories. With CLRX tools on PATH run these commands from the repository root.

```sh
for model in vision docling engram
do
    base=$model
    if [ "$model" = engram ]; then base=rows; fi
    file=kernels/$model/$base.cl
    python3 -B tools/compile/compile_lab.py "$file" --out "$LAB/$model"
    python3 -B tools/compile/compile_bundle.py "$file" --out "$NATIVE/$model"
    python3 -B tools/compile/audit_bundle.py "$NATIVE/$model/kernels.bin" \
      --disassembler "$(command -v clrxdisasm)" --assembler "$(command -v clrxasm)" \
      --out "$AUDIT/$model"
done
python3 -B -m references.image_attention "$LAB" "$LAB"
```

Ten seeded causal attention checks span the first position, tile boundaries and a final eight-row tile ending at position 16,384. The CPU reference uses FP64 softmax and the same FP16 keys and values. All maximum absolute errors were below 0.00002. This tests attention in isolation. Full-sequence 16K accuracy remains open.

## Granite Vision 5.0 4B

Use [IBM GGUF](https://huggingface.co/ibm-granite/granite-vision-5.0-4b-GGUF/tree/ece35908dd121d0c881e24aab3808aac13653b67), Q4_K_M and the BF16 multimodal projector. The Python loader pins both file digests. Build CPU-only shared libraries with mtmd from [llama.cpp e07f2c6c](https://github.com/ggml-org/llama.cpp/tree/e07f2c6cb5a89f7a6439f39656fc24d2ad80455e). Set LLAMA and LIB to that source root and the absolute directory containing the built libraries, respectively.

```sh
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I "$LLAMA/include" \
    -I "$LLAMA/ggml/include" -I "$LLAMA/tools/mtmd" engines/vision/encode.cpp \
    -L "$LIB" -Wl,-rpath,"$LIB" -lmtmd -lllama -lggml -lggml-base -o "$WORK/encode"
python3 -B -m engines.vision.decode "$GGUF" "$PAGE" --modules "$LAB" \
    --helper "$WORK/encode" --width 8
```

The helper receives open files for one trusted PNG, the vocabulary and the projector. It exits after encoding. Eight feature planes supply the initial embedding and seven later injections. Decode uses Q4_K and Q6_K directly. Explicit FMA keeps the order of the scalar and grouped multiplies consistent under the pinned compiler. The complete generated vocabulary hashes matched between widths one and eight on the 300-image-token receipt. Three simple synthetic receipts returned all six requested fields at both resolutions. A known crop and two tables worked. Blank cells yielded a comma where the instruction requested “missing”.

## Granite Docling V2 2B

Use [IBM's 8-bit MLX release](https://huggingface.co/ibm-granite/granite-docling-v2-2b-mlx/tree/893a0b601f59a2d0415f683236c02b69f99fd8c5). The pinned files are listed in [official.py](../engines/docling/official.py). The frontend uses CPU PyTorch 2.15, Transformers 5.23.0, tokenizers 0.23.3, Pillow and NumPy. Keep HF_HUB_OFFLINE=1 and local immutable inputs. The tested processor backend is PIL.

```sh
python3 -B -m engines.docling.page "$MLX" "$PAGE" --modules "$LAB" --work "$WORK"
```

The encoder process exits before decoder admission. Original U8 groups of 64 with BF16 scales and biases stay packed. BF16 vision and four FP32 feature planes are separate from the packed language weights. Width one and width eight agreed on the complete generated vocabulary hashes for all three receipts. The CPU reference expands language weights for comparison only. Its text fields agreed but markup and geometry can differ. The optional `--single-tile` caps the processor at one 512-pixel tile. On a synthetic stock sheet it reduced input from 5,432 to 268 positions, recovered the row values and lost the heading. Use full processing when page structure matters.

## Memory and limitations

Both use FP16 KV for 16,384 positions and FP32 accumulation. Each decoder can use `--stage-images` to rebase the current descriptor and upload at most eight rows per plane. A fence before reuse protects outstanding consumers. GPU feature storage for Vision on a 744-image-token input fell from 60,948,480 bytes to 655,360. Docling on 256 image positions fell from 8,388,608 to 262,144. The host retains its source, partial batches upload padding, and synchronization can cost time. All six staged comparisons matched the respective full-upload output IDs and logit hashes.

The observed packed GPU allocations exclude CPU preprocessing, drivers, tables outside the graph, runtime programs and the OS. There is no native PS4 allocator or command emitter for these two graphs yet. Test simultaneous admission, physical page service, frontend peak memory, complete document accuracy and thermals separately.
