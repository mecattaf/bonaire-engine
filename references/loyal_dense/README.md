# Loyal 6GB CPU reference

[The original GGUF](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693)
and its Apache-2.0 runtime patch were used with the publisher's
[pinned llama.cpp revision](https://github.com/ggml-org/llama.cpp/tree/1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c)
(MIT). The 6,163,839,520-byte file passed the published SHA-256 check.
No conversion or editing was performed. The patch applies the sign vector
**after** each normalized 1024-element Walsh-Hadamard transform.

The [receipt](receipt.json) records two short greedy probes on the Strix
CPU, each run twice in fresh processes. Prompt IDs, the five largest
logits at every step and emitted token IDs were identical across repeats.
Both prompts are fixed no-thinking ChatML strings with special-token
parsing. The fixture uses greedy selection for repeatability, without
temperature or presence penalties. It does not evaluate the publisher's
recommended sampling configuration.

| Probe | Prompt tokens | Output before end-of-turn | Answer |
| --- | ---: | --- | --- |
| [Square a Python variable](square.json) | 33 | `return x * x` | Correct |
| [Evaluate a Python sum](sum.json) | 37 | `10` | Incorrect. The squares from 0 through 4 sum to 30. |

These traces provide comparison points for the engine. A matching token
sequence can reproduce an incorrect answer. The CPU backend uses
[Q8_K activation dot products for TQ1_0](https://github.com/ggml-org/llama.cpp/blob/1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c/ggml/src/ggml-cpu/ggml-cpu.c#L410-L415).
Differences from FP32 activation kernels warrant separate numerical checks.
The CPU allocated a 16,384-token context with 1,024 MiB of FP16 KV and
149.62 MiB of FP32 recurrent buffers. Neither probe filled that context.
No PS4 execution, device memory admission or speed is established here.

## Reproduce

On the compute host, enter a private runtime with `runtime-test -- bash`
through `fleet-exec`. Use a staged checkout and set `MODEL` to an absolute
path to the original GGUF. The run used GCC 15.3, CMake 4.3.4 and Ninja
1.13.2. The following commands start in the checkout root. The CMake
version stamp can say unknown because the pinned archive has no Git
metadata. Binary hashes can change with build paths and compiler versions.

```bash
set -e
ref=$PWD/references/loyal_dense
cd "$(mktemp -d /tmp/loyal-cpu.XXXXXXXX)"
cp "$ref/smoke.cpp" .
base=https://huggingface.co/LoyalAI/loyal-6gb/resolve/5a1e0aadca6e25468146e0ef18e1f191102de693
curl -fsSL "$base/runtime/llama-cpp-explicit-post.patch" -o llama-cpp-explicit-post.patch
echo 'ca5c760cb0879a83279f9d0675892b1b8b9e0f7b62a736bb960a87f8784c39b6  llama-cpp-explicit-post.patch' | sha256sum -c -
echo "fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079  $MODEL" | sha256sum -c -
commit=1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c
curl -fsSL "https://codeload.github.com/ggml-org/llama.cpp/tar.gz/$commit" -o cpp.tar.gz
echo 'b529c6955021d857770c66827abf3139377442f1ac0245ba75031cfd772691e1  cpp.tar.gz' | sha256sum -c -
mkdir cpp
tar -xzf cpp.tar.gz -C cpp --strip-components=1
git -C cpp apply --check ../llama-cpp-explicit-post.patch
git -C cpp apply ../llama-cpp-explicit-post.patch
cmake -S cpp -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DGGML_NATIVE=ON -DGGML_CUDA=OFF -DGGML_HIP=OFF -DGGML_BLAS=OFF \
  -DGGML_OPENMP=OFF -DGGML_CCACHE=OFF -DLLAMA_BUILD_COMMON=OFF \
  -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_TESTS=OFF \
  -DBUILD_SHARED_LIBS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O2 -DNDEBUG"
cmake --build build --parallel 6 --target llama
g++ -std=c++17 -O2 -Icpp/include -Icpp/ggml/include smoke.cpp \
  -Lbuild/bin -Wl,-rpath,"$PWD/build/bin" -lllama -o smoke
for name in sum square; do
  ./smoke "$MODEL" "$name" >"$name.json" 2>"$name.log"
  ./smoke "$MODEL" "$name" >"$name-replay.json" 2>"$name-replay.log"
  cmp "$name.json" "$name-replay.json"
  diff -u "$ref/$name.json" "$name.json"
done
```
