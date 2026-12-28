# SPDX-License-Identifier: GPL-3.0-only
"""Compare the main indexed graph with early verified-package Engram reads."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from engines.engram.bench import History, RESET, U, bind, stats
from engines.qwen4 import pack
from engines.qwen4.graph import Graph, PLE, MODULES
from references.loyal_gpu.device import Device

clock = time.monotonic_ns


def previous(tokens):
    prev = tokens[-1] if tokens else RESET
    older = tokens[-2] if len(tokens) > 1 and prev != RESET else RESET
    return prev, older


class Early(Graph):
    """Own a separate direct descriptor and one issuer. No draft state here."""

    def start(self, lib):
        if self.layout.dense[PLE] != 436604208:
            raise ValueError("unsupported Engram base")
        a = os.fstat(self.fd)
        self.direct = os.open(
            "/proc/self/fd/" + str(self.fd), os.O_RDONLY | os.O_DIRECT | os.O_CLOEXEC
        )
        b = os.fstat(self.direct)
        if (a.st_dev, a.st_ino, a.st_ctime_ns) != (b.st_dev, b.st_ino, b.st_ctime_ns):
            os.close(self.direct)
            raise ValueError("different local package")
        self.lib = lib
        self.reader = lib.trial_open(None, self.direct, 4, 1)
        if not self.reader:
            os.close(self.direct)
            raise OSError(C.get_errno(), "opening direct Engram reader")
        self.lane = ThreadPoolExecutor(max_workers=1)
        self.pending = None
        self.times = []

    def close(self):
        self.lane.shutdown(wait=True)
        self.lib.trial_close(self.reader)
        os.close(self.direct)

    def issue(self, token, history):
        started = clock()
        ids = (U * 1)(token)
        data = (C.c_ubyte * 1408)()
        if self.lib.trial_fetch(self.reader, C.byref(history), ids, 1, data, 1408):
            raise OSError(C.get_errno(), "reading early packet")
        return bytes(data), (history.prev, history.older), started, clock()

    def append(self, token, **kwargs):
        if type(token) is not int or not 0 <= token < 248320 or self.pending is not None:
            raise ValueError("early append rejected")
        history = History(*previous(self.history))
        self.issued = clock()
        self.pending = self.lane.submit(self.issue, token, history)
        return super().append(token, **kwargs)

    def ple_packet(self):
        needed = clock()
        packet, history, started, ready = self.pending.result()
        waited = clock() - needed
        self.times.append(
            (started - self.issued, ready - started, needed - self.issued, waited, ready <= needed)
        )
        self.pending = None
        if previous(self.history) != history:
            raise ValueError("packet arrived for another token history")
        return packet


def trial(args, f, layout, tokens, cls):
    d = Device(args.modules, None)
    rows = []
    try:
        for module in MODULES:
            d.load(*module)
        g = cls(d, f, layout, args.slots)
        if cls is Early:
            g.start(bind(args.library))
        try:
            for t in tokens:
                routes, logits, _ = g.append(t)
                rows.append(
                    dict(
                        routes=hashlib.sha256(routes.tobytes()).hexdigest(),
                        logits=hashlib.sha256(logits.tobytes()).hexdigest(),
                        winner=int(logits.argmax()),
                    )
                )
            if cls is Graph:
                return rows, {}
            times = np.asarray(g.times)
            timing = {}
            for i, key in enumerate(("dispatch", "lookup", "lead", "wait")):
                timing[key] = dict(
                    median_us=float(np.median(times[:, i])) / 1000,
                    p95_us=float(np.percentile(times[:, i], 95)) / 1000,
                )
            return rows, dict(
                timing=timing,
                ready=int(times[:, 4].sum()),
                stats=stats(g.lib, g.reader),
                device=d.hip.name,
                modules=d.hashes,
            )
        finally:
            if cls is Early:
                g.close()
    finally:
        d.close()


def run(args):
    record = json.loads((args.root / "code-mtp.json").read_text())
    prompt = list(map(int, (args.root / "code" / "tokens.txt").read_text().split()))[
        : record["prompt"]
    ]
    if not len(prompt) <= args.length <= len(prompt) + len(record["output"]):
        raise ValueError("expected a complete prompt and available continuation")
    tokens = prompt + record["output"][: args.length - len(prompt)]
    tokens += [248046, 248044, 248044, 0, 248319, 248044, 0, 248319]
    with (args.root / "models/main.bq4").open("rb") as f:
        layout = pack.admit(f, "main")
        print("admission passed", flush=True)
        a, _ = trial(args, f, layout, tokens, Graph)
        b, report = trial(args, f, layout, tokens, Early)
    if a != b:
        raise ValueError("changed observations")
    report.update(
        console_qualified=False,
        bitwise_equal=True,
        positions=len(tokens),
        input_sha256=hashlib.sha256(np.asarray(tokens, "<u4").tobytes()).hexdigest(),
        slots_per_stride=args.slots,
        scope="Two Strix HIP main graph runs. Fixed IDs and boundary cases.",
        network=[
            line.split(":")[0].strip()
            for line in Path("/proc/net/dev").read_text().splitlines()[2:]
        ],
        observations_sha256=hashlib.sha256(json.dumps(a, sort_keys=True).encode()).hexdigest(),
    )
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("library", type=Path)
    ap.add_argument("root", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--length", type=int, default=128)
    ap.add_argument("--slots", type=int, default=224)
    ap.add_argument("--modules", type=Path, default=Path("lab"))
    args = ap.parse_args()
    args.output.write_text(json.dumps(run(args), indent=2) + "\n")
