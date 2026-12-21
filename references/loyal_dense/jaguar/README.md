# Jaguar-targeted CPU reference

Use the [same two-prompt fixture, verified GGUF and patched source](../README.md).
The static executable was compiled for AMD Jaguar using a GCC 16.2.0
x86_64-linux-musl toolchain. Both short runs on Strix produced the same
greedy IDs as the native CPU reference. Logits differ, including some
lower-ranked alternatives. The input file stays unmodified. Inspect
[square.json](square.json), [sum.json](sum.json) and the [ISA check](audit.json).
The executable has no production admission or thermal controls. Keep testing
in an isolated lab. No console execution, sustained performance or memory
admission is established by these checks.

After applying the publisher's patch as described in the parent directory,
start with an unused build directory and set CC and CXX to the musl
cross-compilers. Use the private runtime on the compute host.

```bash
flags="-march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-fma4 -mno-bmi2"
cmake -S cpp -B jaguar -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_FLAGS="$flags" -DCMAKE_CXX_FLAGS="$flags" \
  -DCMAKE_CXX_FLAGS_RELEASE="-O2 -DNDEBUG" -DCMAKE_EXE_LINKER_FLAGS=-static \
  -DGGML_NATIVE=OFF -DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_BMI2=OFF \
  -DGGML_FMA=OFF -DGGML_F16C=ON -DGGML_STATIC=ON -DBUILD_SHARED_LIBS=OFF \
  -DGGML_CUDA=OFF -DGGML_HIP=OFF -DGGML_BLAS=OFF -DGGML_OPENMP=OFF \
  -DGGML_CCACHE=OFF -DLLAMA_BUILD_COMMON=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
  -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_TESTS=OFF
cmake --build jaguar --parallel 6 --target llama
"$CXX" -std=c++17 -O2 $flags -static -Icpp/include -Icpp/ggml/include smoke.cpp \
  -Wl,--start-group jaguar/src/libllama.a jaguar/ggml/src/libggml*.a \
  -Wl,--end-group -pthread -lm -o loyal-smoke-btver2
python3 "$ref/../../tools/check_jaguar.py" loyal-smoke-btver2
for name in square sum; do
  ./loyal-smoke-btver2 "$MODEL" "$name" >"$name.json" 2>"$name.log"
done
```

The measured binary SHA-256 is
`97ff1f0d75535b2e02504435891ced2142f5bf480ae4947f4075508801713cd1`.
Compiler paths and linking options may affect binary hashes.
