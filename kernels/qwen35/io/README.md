# Published PTQ embedding and vocabulary head slice

`ptq_embedding` decodes selected embedding rows directly from the published
PTQ1_0 t1p tiles into F32. The existing `ifwht_4096` transform applies the
published inverse D(Hx). The kernel checks complete 64-row tiles, complete
128-column codec blocks and token bounds before reading packed weights.
Each output row has a status word: zero for valid input and one for rejected
shape/token input. Rejected rows are not written.

The native bundle contains one kernel, with 256 threads and wave64. Its
40-byte argument record holds four GPU pointers at offsets 0, 8, 16 and 24,
then the vocabulary rows and embedding columns at 32 and 36. It retains the
six-user-SGPR/SGPR4 kernarg convention. The manifest binds the pinned compiler,
source, resource fields and exact code bytes. Resource and instruction audits
passed; numerical GPU execution remains pending, so its status is `builds`.

`references/io_paths.py` supplies a bounded CPU consumer of the same prepared
layout. Its I/O qualification decodes selected embedding rows and projects
three external hidden-state fixtures through the complete 248320-row head.
The independent reference reads original GGUF blocks through the pinned Prism
C codec, uses scalar ordered Hadamard transforms and FP64 head accumulation.
The normalization weights are a shared original-source fixture input; their
prepared bytes are covered by full-source reconstruction and a separate
independent norm-read comparison.

The final CPU receipt is
`qualification/evidence/io/actual-9b-io-cpu-final.json`. It records 14 passing
cases: eight embedding rows with exact decoded and inverse-transform bits,
three norm/transform inputs and three full-vocabulary projections. All head
weights match the C decoder bit for bit; the largest head NMSE is about
9.52e-14 against the frozen 1e-7 limit, with identical greedy and top-10 IDs.
Wrong-token and wrong-scale controls fail as required. The external run record
reports about 92 MiB peak CPU RSS on the preparation host; this is not console
capacity evidence.

No model layers, recurrent state, tokenizer, chat template or GPU were executed
by that CPU fixture. These results cover the I/O slice and do not satisfy the
full-model B2/R5 gate or make a prepared package runnable.

Reproduce on a suitable CPU preparation host, with source weights and the
prepared package outside Git:

```sh
python3 references/prism/build_dequant.py --output /tmp/bonaire-io/dequant.so
python3 references/verify_io_paths.py \
  --model /path/to/Ternary-Bonsai-2-9B-PTQ1_0.gguf \
  --inventory packages/inventories/bonsai-9b.json \
  --prepared /path/to/ternary-bonsai-2-9b-ptq \
  --oracle /tmp/bonaire-io/dequant.so --output /tmp/bonaire-io/result.json
```

The preparation host is selected by the operator. Tom's agent workflow routes
compilation and substantial fixture work to compute and runs tests through
the declared runtime isolation wrapper.
