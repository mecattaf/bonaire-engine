# Bonsai2B tied-table CPU I/O evidence

`protocol.json` was frozen before the actual-weight run. It pins the published
2B PTQ source, semantic donor, independent references, numerical criteria,
fixture seed and negative controls. `actual-cpu.json` records 15 passing cases:
one exact prepared/source F32 norm comparison, eight embedding rows, three
normalization/transform inputs and three complete 248320-row vocabulary heads.

The candidate consumes existing v4 prepared t1p tiles. The independent weight
reference consumes original GGUF blocks through the pinned Prism C codec;
its compiled identity is in `../io/dequant.json`. The separate block 512
transform oracle uses both scalar ordered F32 butterflies and the pinned
loader's dense parity-matrix formula with FP64 accumulation. The complete
table is decoded bit for bit; no second stored output table is created.

All six negatives reject: inverse direction before the tied head, whole-width
H2048 instead of block 512, a second norm fold, forward direction after lookup,
the wrong token row, and a real inventory sign mutation. All greedy/top-10
IDs match and the largest numerical NMSE is 8.93e-14 against the frozen 1e-7
limit. Exact decoded weights and ordered inverse-transform bits have zero
mismatches. Candidate final-norm bytes come from prepared storage; reference
norm bytes come independently from the original source.

`actual-cpu.run.json` records 27.58 seconds and 78760 KiB peak CPU RSS on Strix.
This is fixture resource use, not console capacity or throughput evidence.
The receipt SHA256 is
`8f6380f425d5ca831e41890f3ac46a21c470bbbd1c8163f19ade85f50b13274d`.
No transformer layers, generation, sampler or GPU were executed.

Reproduce the CPU run on a suitable preparation host with the exact source
and prepared package outside Git:

```sh
python3 references/prism/build_dequant.py --output /tmp/bonaire-2b-io/dequant.so
python3 references/verify_bonsai2b_io.py \
  --model /path/to/Ternary-Bonsai-2-2B-PTQ1_0.gguf \
  --inventory packages/inventories/bonsai-2b-ptq.json \
  --prepared /path/to/ternary-bonsai-2-2b-ptq \
  --oracle /tmp/bonaire-2b-io/dequant.so \
  --protocol qualification/evidence/bonsai2b-io/protocol.json \
  --output /tmp/bonaire-2b-io/result.json
```

`semantic-sources.json` records immutable primary-source URLs and downloaded
file hashes used for the source audit. Those upstream full-model graphs were
read, not executed by this fixture. `model-metadata.json` separately compares
the archived 2B/9B tokenizer metadata and records calculated memory components.
Its reproducible bounded-header protocol is
`protocols/model-metadata.py --prepared-root /path/to/v4 --output /tmp/model-metadata.json`.
Those calculations exclude all declared overheads and establish no memory-fit
result. Tom's agent workflow routes substantial work to compute and uses the
declared runtime isolation wrapper there.
