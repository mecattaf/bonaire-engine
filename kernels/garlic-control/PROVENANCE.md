# Unchanged Garlic control kernels

Harvested from `leonardo-alegria/garlic-llm` at
`e8263d9cea086297d826092b668d5c86a89a793a`, `chat/assets_9b/kernels.bin`.
GPL-3.0; see repository LICENSE and NOTICE. The source directory is the exact
upstream shader tree, including its per-file comments. No code is run by harvest.

Bundle SHA-256: `5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa`.
Text SHA-256: `1bfafc89262aecd93ea02e2465ba562cf4c650c12f59c604e36abb28bd10873d`.
130 kernels; 411460 text bytes; six user SGPRs; kernarg starts at SGPR4;
256-byte entry alignment; scratch-enable clear; at most 32768 LDS bytes.

The upstream binary's compiler executable hash was not recorded. Rebuilding
with the prescribed clang 21.1.8 is a separate diagnostic. Its generated
`s3_relattn2` requires scratch and is rejected; canonical bytes are retained.
Recovered argument schemas/local dimensions are from the unchanged source's
compiler metadata, not evidence that the original text was rebuilt identically.

## Unknowns and proposed defaults

No kernel has run on a console in this implementation. Keep the harvested
bundle as the control and qualify the runtime with operator-returned results.
