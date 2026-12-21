# Static call evidence for a Pups worker

**Kythe is practical for small TypeScript projects on the build host.**
Send a worker the few relevant call sites and declarations, keeping the
compiler and full index outside the prompt. For Bonaire C++ the existing
[Clang results](../qualification/evidence/2026-12-21/loyal/clang/cards.json)
give a useful starting point. Native Kythe C++ indexing remains unverified
here. This is offline retrieval evidence. No model changes, deployed
service or console performance claims are involved.

## A real index

On Strix we compiled the [TypeScript indexer](https://github.com/kythe/kythe/tree/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript)
from Kythe v0.0.76, [Apache 2.0](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/LICENSE).
The indexer processed its own four modules and, separately, its
[call-graph fixture](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript/testdata/refcall.ts).

| Input | Entries | Definition edges | Call sites | With a local target | Joined to both endpoints |
|---|---:|---:|---:|---:|---:|
| [Four modules](../qualification/evidence/2026-12-21/loyal/kythe/cards.json) | 32,090 | 1,011 | 747 | 420 | 418 |
| [Fixture](../qualification/evidence/2026-12-21/loyal/kythe/sample.json) | 164 | 13 | 9 | 9 | 4 |

The project stream was 7,549,076 bytes. Of the 747 sites, 327 lack a
definition for the target in this index. Two more have a synthetic
file-level caller at byte range [0,0). The fixture has five such calls.
The full graph retains unresolved sites. The short records require a
unique caller and a nonempty local source span for each endpoint.
We preserved 19 project records selected for inspecting easily confused
names and all four fixture joins. This is a diagnostic sample, unsuitable
for estimating retrieval accuracy.

Two different calls to `pathToVName` illustrate the benefit. The
[call on line 505](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript/indexer.ts#L505)
targets a class method on line 590. The
[call on line 687](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript/indexer.ts#L687)
targets an [interface declaration](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript/plugin_api.ts#L193).
A worker can cite the exact static declaration. Claiming the concrete
implementation ran would require separate evidence.

## Reliability checks

The [reproduction controls](../qualification/evidence/2026-12-21/loyal/kythe/checks.json)
show why file order and the build environment belong in the record.

* Rebuilding the indexer in a second directory with the same dependencies
  reproduced the project stream byte for byte. Moving the sources and
  using an external copy of the indexer changed external paths in the
  stream. All 418 local records remained identical in both relocation tests
  with external tooling.
* Putting the indexer source first produced absolute file paths. The
  reader rejected that export. A separate comparison paired 747 unique
  anchors by basename and signature across these two orders. One target
  changed. At [line 2785](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript/indexer.ts#L2785)
  the recorded target switched between the concrete indexer and its plugin
  interface. Pin the source order. Treat disagreement as ambiguity.
* An initial containment check yielded 398 joined calls. A named arrow
  function may bind its name *before* the indexed expression. Joining
  the two spans by exact VName recovered 20 sites, including 19 calls
  inside one nested function. The stored 19 project records and IDs were
  unchanged. The archive's `joined` field changed from 398 to 418.

## What the importer accepts

[The reader](../references/loyal_memory/kythe.py) uses the standard
[entry JSON encoding](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/go/platform/tools/entrystream/entrystream.go)
with one record per line and base64 fact values. Use
`entrystream --write_format=json` for a native delimited stream.
Aggregated entry sets and structured facts use different encodings.

It follows [Kythe's static call graph](https://kythe.io/docs/schema/callgraph.html).
An anchor points at a semantic target via `ref/call`, `ref/call/direct`
or `ref/call/implicit`. Only explicit semantic `childof` parents count as
callers. Ordinary references and `childof/context` cannot establish a call.
The reader keeps all five [VName fields](https://kythe.io/docs/schema/),
preserves definition and binding spans separately, and leaves uncertain
joins out of the compact view. Signatures are opaque identifiers. The
reader does not chase forward declarations, overloads, aliases or runtime
overrides. The compact line is for display. Resolve conflicts using the
full VNames, exact revision and byte spans.

The caller supplies a trusted source revision and expected export digest.
The importer checks the stream SHA-256, canonical relative paths, matching
file text, UTF-8 byte bounds and conflicting location facts. This small
reader supports one anchor corpus with an empty VName root, UTF-8 files,
and streams up to 64 MiB. Byte offsets start at zero with exclusive ends.
Lines and byte columns start at one. Rejecting missing file text is
intentional. The revision is a caller assertion, so verify it against the
checkout independently. Source checks cannot authenticate an arbitrary
indexer's interpretation. Keep raw exports private because they contain
source text. A changed build, file digest or stream requires revalidation.
A stable card ID names an edge within a revision and provides no authority
by itself.

## Reproduce the TypeScript checks

The public source pin is `26056edfc953b5d4ea0ed8e94db072caa7f7d4c7`.
In a clean scratch directory preserve the upstream paths of the four
TypeScript modules and `testdata/refcall.ts`. Use the `tsconfig` object
in the controls as root `tsconfig.json`. The [native command-line entry
point](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript/indexer.ts#L2815)
uses literal corpus `corpus`. For other projects the native indexing API
supports explicit file VNames. Check compiler diagnostics separately.
The demonstration CLI can emit partial results even when analysis fails.

We used Node 24.22.3 and local dependencies verified against the
[upstream lock](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/pnpm-lock.yaml)
without package installation hooks. The versions were TypeScript 5.3.2,
@types/node 20.10.3, undici-types 5.26.5, source-map-support 0.5.21,
source-map 0.6.1 and buffer-from 1.1.2. In an isolated compute runtime,
run the following from the prepared source directory with `ENGINE` set
to the checkout containing this document.

```sh
set -eu
node node_modules/typescript/bin/tsc -p tsconfig.json --noEmitOnError
indexer=dist/kythe/typescript/indexer.js
node "$indexer" tsconfig.json kythe/typescript/testdata/refcall.ts > sample.jsonl
node "$indexer" tsconfig.json kythe/typescript/kythe.ts kythe/typescript/utf8.ts \
  kythe/typescript/plugin_api.ts kythe/typescript/indexer.ts > project2.jsonl
export KYTHE_TS_EXPORT="$PWD"
cd "$ENGINE"
python3 -B -m unittest discover -s tests -p test_loyal_kythe.py -v
python3 -B -m references.loyal_memory.kythe "$KYTHE_TS_EXPORT/project2.jsonl" \
  --root "$KYTHE_TS_EXPORT" --corpus corpus \
  --revision 26056edfc953b5d4ea0ed8e94db072caa7f7d4c7 \
  --sha256 b87d3173919ff73e4999b1ca747365f1536b5642ea4c2e137f31ec9a730b0d27 \
  --cards --out "$KYTHE_TS_EXPORT/local.json"
```

Omit `--cards` to retain all definition and call edges. Seven tests passed
on Strix, including independent reading of both actual exports. Without
`KYTHE_TS_EXPORT` the real-stream test skips. The receipt checks and
synthetic tests still run.

## C and C++ adoption

For a project with an existing [compilation database](https://www.kythe.io/examples/),
use the [native CMake extraction path](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/go/extractors/config/runextractor/README.md)
or capture a trusted translation unit with the C++ extractor, preserving
the project's include paths, macros and target flags. Index its kzip
with the native C++ indexer, then use the JSON conversion above. Check
whether the extractor's VName rules and exported text meet the local
reader's constraints. Keep different build configurations separate.
Compile commands can run tools, so review them before extraction.

The [v0.0.76 release bundle](https://github.com/kythe/kythe/releases/tag/v0.0.76)
is about 354 MB compressed. We did not fetch it or run a C++ indexer.
For the current small C++ target, first use the tested Clang data. The
next useful Kythe test would compare the same source revision, flags
and call sites across translation units, counting missing, ambiguous and
conflicting targets before adding cross-language lookup.
