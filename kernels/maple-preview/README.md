# Maple kernel source and rejected offline builds

The immutable donor is Fanom2813/garlic-llm at
`0dbdb782c57c2e686d8e2320cbd1dc78231a48ee`, GPL-3.0. The files under `donor/`
are unchanged `shaders/maple.cl`, `shaders/common.h`, `shaders/attn.h` and
the repository licence. Their source hashes are in `offline-build.json`.

The Maple weight preparation is separate and passed exact whole-GGUF
reconstruction. Its TQ1_0 storage has 256 weights per 54-byte block; it is not
Prism PTQ1_0. The reversible preparation retains all published scale/code bits
and has independent comparisons against the pinned donor packing.

The full native kernel build remains blocked. With pinned Clang 21.1.8,
the unchanged no-spill guard rejects SGPR spill metadata in `mv_t1i`, `mv_q4kh`
and `mv_t1g`. LLVM's native `-amdgpu-scalarize-global-loads=false` option
eliminates the first two spills and reduces the last to 11, but the complete
bundle is still rejected. The option's exact behavior is defined in
`llvm/lib/Target/AMDGPU/AMDGPUTargetMachine.cpp` at `llvmorg-21.1.8`.

Both recorded builds use the reviewed single `-save-temps=obj` pipeline.
Instruction audits report no forbidden instructions. Resource rejection is
retained, with assembly/object identities and per-kernel spill counts in the
receipt. No `kernels.bin` was promoted, no provider was registered and no GPU
or PS4 was used. The existing compiler and runtime guards remain unchanged.

Source links:

- [Maple kernels](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl)
- [Packing reference](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py)
- [LLVM scalarization option](https://github.com/llvm/llvm-project/blob/llvmorg-21.1.8/llvm/lib/Target/AMDGPU/AMDGPUTargetMachine.cpp)

Prepared weights do not establish an executable Maple graph. Expert routing,
layer scheduling, cache behavior, full-model numerical checks and original
console qualification remain separate work.
