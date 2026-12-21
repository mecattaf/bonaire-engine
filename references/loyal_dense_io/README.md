# Loyal 6GB vocabulary check

This CPU check reads the original [LoyalAI/loyal-6gb GGUF](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693) and verifies its SHA-256 and GGUF header. Neither untied vocabulary matrix appears in the 400-entry Hadamard transform list. The C implementation consumes the published row order directly, with 1,680 bytes per Q2_K input row and 2,200 bytes per Q3_K output row.

The independent decoder is [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp/blob/50283ac0e2d0eb3ff3b7b12cbf24cb46ffad9abb/ggml/src/ggml-quants.c) under the MIT license. Build its unmodified ggml-base target from the pinned checkout outside this repository. Run from the Bonaire root in an isolated Strix build environment with a fresh scratch directory.

```sh
cmake -S "$LLAMA" -B "$SCRATCH/build" -G Ninja -DGGML_NATIVE=OFF -DGGML_CPU=OFF \
  -DLLAMA_BUILD_COMMON=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
  -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_SERVER=OFF -DBUILD_SHARED_LIBS=ON \
  -DCMAKE_C_FLAGS=-ffp-contract=off -DCMAKE_BUILD_TYPE=Release
cmake --build "$SCRATCH/build" --target ggml-base -j4
gcc -std=c11 -O3 -march=btver2 -mtune=btver2 -ffp-contract=off -fPIC -shared \
  -Wall -Wextra -Wpedantic -Werror references/loyal_dense_io/dense_io.c -lm -o "$SCRATCH/dense_io.so"
python3 -m references.loyal_dense_io.verify "$MODEL" "$SCRATCH/build/bin/libggml-base.so" "$SCRATCH/dense_io.so"
```

[Strix receipt](result.json) compares every decoded FP32 bit with ggml. For one deterministic synthetic hidden vector, both paths receive the same input after final RMS normalization with the GGUF weights. The C head accumulates eight FP32 partial sums per logit. The reference reduces in FP64. The acceptance criteria are finite outputs, identical ordered top ten and NMSE at most 1e-7 across the entire vocabulary. This covers vocabulary I/O only. It leaves transformer layers, GPU arithmetic and console inference unverified.
