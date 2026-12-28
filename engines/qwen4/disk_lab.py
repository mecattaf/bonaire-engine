# SPDX-License-Identifier: GPL-3.0-only
"""Internal-disk research profile. Paired prompt, main-only decode, verified lookup reuse.

Only the packed main file and its index are opened. HIP on Strix is a numerical
test. Counts describe logical demand, including pages that Linux might cache.
"""

import argparse
from collections import Counter
from contextlib import ExitStack
from functools import partial, lru_cache
from hashlib import sha256
import json
from pathlib import Path
import socket

from engines.common.local_files import check_local_tree, require_regular_local
from engines.qwen4 import integrity
from engines.qwen4.graph import MODULES, CONTEXT, EMBED, PLE
from engines.qwen4.residency import Exclusive
from engines.qwen4.promote import Promote, Mixed
from engines.qwen4.text_lab import PROMPTS
from engines.qwen4.verify_pair import PairGraph
from engines.qwen4.vocab import EOG, Vocab
from references.loyal_gpu.device import Device


class CachedRows(integrity.Indexed):
    """Keep immutable, authenticated rows for one open package and sequence."""

    def __init__(self, fd, catalog):
        super().__init__(fd, "main", catalog)
        self.lookup = Counter()
        self.rows = {
            k: lru_cache(maxsize=n)(partial(self.fetch, k)) for k, n in [(PLE, 8192), (EMBED, 512)]
        }

    def fetch(self, k, i):
        before = self.read_calls
        result = super().row(self.fd, k, i)
        self.lookup[k + ".leaves"] += self.read_calls - before
        return result

    def row(self, fd, key, i):
        if fd != self.fd or key not in self.rows or type(i) is not int:
            raise ValueError("invalid cached lookup")
        self.lookup[key + ".requests"] += 1
        return self.rows[key](i)

    def usage(self):
        return dict(
            self.lookup, **{k + ".hits": fn.cache_info().hits for k, fn in self.rows.items()}
        )


def generate(g, tokens, length):
    if not tokens or length < 1 or len(tokens) + length - 1 > CONTEXT:
        raise ValueError("bad sequence length")

    def snapshot():
        return dict(
            checked_bytes=g.layout.read_bytes,
            checked_calls=g.layout.read_calls,
            lookups=g.layout.usage(),
            experts={stride: dict(pool.counters) for stride, pool in g.pool.items()},
        )

    initial = snapshot()
    routes = sha256()
    for pos in range(0, len(tokens), 2):
        if pos + 1 < len(tokens):
            _, scores, ids, _ = g.pair(
                tokens[pos], tokens[pos + 1], known=True, output=pos + 2 == len(tokens)
            )
        else:
            ids, scores, _ = g.append(tokens[pos])
        routes.update(ids.tobytes())
    after_prompt = snapshot()
    output = [int(scores.argmax())]
    steps = []
    while len(output) < length and output[-1] not in EOG:
        prev = (g.layout.read_bytes, g.layout.read_calls)
        ids, scores, _ = g.append(output[-1])
        routes.update(ids.tobytes())
        output.append(int(scores.argmax()))
        steps.append(
            dict(
                logits_sha256=sha256(scores.tobytes()).hexdigest(),
                checked_bytes=g.layout.read_bytes - prev[0],
                checked_calls=g.layout.read_calls - prev[1],
            )
        )
    return dict(
        prompt=tokens,
        output=output,
        feedback=steps,
        initial=initial,
        after_prompt=after_prompt,
        final=snapshot(),
        routes_sha256=routes.hexdigest(),
    )


def trial(
    folder,
    modules,
    vocab_tool,
    case,
    length,
    slots=256,
    host=552,
    promote=False,
    mixed=False,
    predict=False,
):
    if predict and (mixed or promote):
        raise ValueError("predict includes its own admission policy")
    devices = [name for _, name in socket.if_nameindex()]
    if devices != ["lo"]:
        raise ValueError("require an isolated network namespace")
    with vocab_tool.open("rb") as tool:
        require_regular_local(tool.fileno())
    sources = MODULES + [("qwen-twin", "twin.cl")]
    for mod, _ in sources:
        check_local_tree(modules / mod)
    with ExitStack() as stack:
        f = stack.enter_context((folder / "main.bq4").open("rb"))
        cat = stack.enter_context((folder / "main.bq4.index").open("rb"))
        layout = CachedRows(f.fileno(), cat)
        vocab = Vocab(vocab_tool, f)
        prompt = PROMPTS[case]
        tokens = vocab.encode(prompt)
        if vocab.decode(tokens) != prompt.encode():
            raise ValueError("prompt roundtrip")
        d = Device(modules, None)
        stack.callback(d.close)
        for mod in sources:
            d.load(*mod)
        if predict:
            from engines.qwen4.predict import PredictGraph

            g = PredictGraph(d, f, layout, slots, host=host)
        else:
            g = PairGraph(
                d,
                f,
                layout,
                slots,
                pool=partial(
                    Mixed if mixed else Promote if promote else Exclusive, host=host, half_life=8
                ),
            )
        result = generate(g, tokens, length)
        answer = vocab.decode(result["output"])
        return dict(
            case=case,
            device=d.hip.name,
            interfaces=devices,
            console_qualified=False,
            slots=slots,
            promote=promote or mixed or predict,
            predict=predict,
            mixed=mixed,
            host=host,
            host_capacity_bytes=host * sum(g.pool),
            device_bytes=sum(n for ptr, n in d.buffers.values()),
            catalog_sha256=integrity.ROOTS["main"],
            packed_sha256=integrity.pack.CANONICAL["main"],
            answer_sha256=sha256(answer).hexdigest(),
            modules=d.hashes,
            **result,
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", type=Path)
    ap.add_argument("case", choices=PROMPTS)
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    ap.add_argument("--vocab", type=Path, default=Path("vocab"))
    ap.add_argument("--steps", type=int, default=16)
    ap.add_argument("--slots", type=int, default=256)
    ap.add_argument("--host", type=int, default=552)
    ap.add_argument("--promote", action="store_true")
    ap.add_argument("--mixed", action="store_true", help="Promotion with dual-timescale eviction")
    ap.add_argument("--predict", action="store_true", help="Single-read route score retention")
    a = ap.parse_args()
    print(
        json.dumps(
            trial(
                a.models,
                a.modules,
                a.vocab,
                a.case,
                a.steps,
                a.slots,
                a.host,
                a.promote,
                a.mixed,
                a.predict,
            ),
            indent=2,
        )
    )
