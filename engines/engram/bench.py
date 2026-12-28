# SPDX-License-Identifier: GPL-3.0-only
"""Storage-only, fixed-ID benchmark. Inputs must be immutable and local."""

import argparse
import ctypes as C
import fcntl
import hashlib
import json
import os
from pathlib import Path
import struct
import time

from engines.common.local_files import require_regular_local

U = C.c_uint32
P = C.c_void_p
N = C.c_size_t
CInt = C.c_int
RESET = 248044
MAIN = "ac9130ca2e7904b6aa3d093777e073cfcf70943c601544e4a048feaa664d806e"
PUPS = "26536e3cbf20a709597c901d88dfd09eda4fa84524706e6523269c459b874388"
MAIN_RAW = "15de1f950864ffa55ab2dcfe1da06addb69cff87e83538afed2165024d329e05"


class History(C.Structure):
    _fields_ = [("prev", U), ("older", U)]


class Stats(C.Structure):
    _fields_ = [
        (k, C.c_uint64)
        for k in ("tokens", "pair_hits", "triple_hits", "pages", "batches", "spans", "joins")
    ]


def bind(path):
    lib = C.CDLL(str(path.resolve()), use_errno=True)
    for name, result, types in (
        ("trial_open", P, [C.c_char_p, CInt, CInt, CInt]),
        ("trial_fetch", CInt, [P, P, P, N, P, N]),
        ("trial_stats", CInt, [P, P]),
        ("trial_bytes", N, [P]),
        ("trial_close", None, [P]),
    ):
        f = getattr(lib, name)
        f.argtypes, f.restype = types, result
    return lib


def io():
    fields = dict(r.split(": ") for r in Path("/proc/self/io").read_text().splitlines())
    return int(fields["read_bytes"])


def original(tokens, fd):
    # Independent positive-integer formulation. Original GGUF offset differs
    # from that of the package. Consult previous positions, no shifted arrays.
    sizes = [
        10000019,
        10000079,
        10000103,
        10000121,
        10000139,
        10000141,
        10000169,
        10000189,
        10000223,
        10000229,
        10000247,
        10000253,
        10000261,
        10000271,
        10000303,
        10000339,
    ]
    result = bytearray()
    for pos, x in enumerate(tokens):
        y = tokens[pos - 1] if pos else RESET
        z = tokens[pos - 2] if pos > 1 and y != RESET else RESET
        term = x * 23703573157769 ^ y * 20109073645365
        start = 0
        for k, m in enumerate(sizes):
            if k == 8:
                term ^= z * 8052911324071
            r = start + term % m
            data = os.pread(fd, 88, 436604192 + r * 88)
            if len(data) != 88:
                raise ValueError("short oracle row")
            result.extend(data)
            start += m
    return bytes(result)


def stats(lib, h):
    s = Stats()
    if lib.trial_stats(h, C.byref(s)):
        raise ValueError("stats")
    return {k: int(getattr(s, k)) for k, _ in Stats._fields_}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def trial(lib, base, f, series, mode, depth, width, expected, warm=None):
    if f:
        flags = fcntl.fcntl(f, fcntl.F_GETFL)
        fcntl.fcntl(f, fcntl.F_SETFL, flags | os.O_DIRECT if depth else flags & ~os.O_DIRECT)
    h = lib.trial_open(os.fsencode(base) if base else None, f.fileno() if f else -1, depth, mode)
    if not h:
        raise OSError(C.get_errno(), "trial_open failed")
    result = dict(depth=depth, cache=mode, chunk=width, extra_bytes=lib.trial_bytes(h), runs={})
    stride = 1408 if f else 512
    try:

        def run(tokens, width, history):
            ids = (U * len(tokens))(*tokens)
            dst = (C.c_ubyte * (stride * len(tokens)))()
            before = stats(lib, h)
            read = io()
            start = time.monotonic_ns()
            for i in range(0, len(tokens), width):
                count = min(width, len(tokens) - i)
                if lib.trial_fetch(
                    h,
                    C.byref(history),
                    C.byref(ids, 4 * i),
                    count,
                    C.byref(dst, stride * i),
                    stride * count,
                ):
                    raise OSError(C.get_errno(), "lookup failed")
            ns = time.monotonic_ns() - start
            physical = io() - read
            metrics = {k: v - before[k] for k, v in stats(lib, h).items()}
            metrics.update(read_bytes=physical, wall_ns=ns)
            if metrics["tokens"] != len(tokens):
                raise ValueError("wrong token total")
            return bytes(dst), metrics

        if warm:
            _, result["priming"] = run(warm, 64, History(RESET, RESET))
        for name, (inputs, feedback) in series.items():
            state = History(RESET, RESET)
            a, prompt = run(inputs, width, state)
            b, decode = run(feedback, 1, state)
            full = inputs + feedback
            tail = [RESET, RESET] + full
            if (state.prev, state.older) != (tail[-1], RESET if tail[-1] == RESET else tail[-2]):
                raise ValueError("history mismatch")
            data = a + b
            if expected.setdefault(name, data) != data:
                raise ValueError(f"packet mismatch in {name}")
            result["runs"][name] = dict(
                prompt=prompt,
                feedback=decode,
                input_sha256=digest(struct.pack("<%dI" % len(full), *full)),
                packet_sha256=digest(data),
            )
        return result
    finally:
        lib.trial_close(h)


def checked(path, pin):
    f = path.open("rb")
    require_regular_local(f.fileno())
    before = os.fstat(f.fileno())
    sha = hashlib.file_digest(f, "sha256").hexdigest()
    after = os.fstat(f.fileno())
    if sha != pin or before.st_ctime_ns != after.st_ctime_ns:
        raise ValueError("wrong input " + str(path))
    return f


def run(args):
    lib = bind(args.library)
    root = args.qwen
    out = dict(
        console_qualified=False,
        main_bq4_sha256=MAIN,
        pups_sha256=PUPS,
        network=[
            line.split(":")[0].strip()
            for line in Path("/proc/net/dev").read_text().splitlines()[2:]
        ],
        scope="Local Strix Linux, CPU lookup only, no timing of inference.",
    )
    if out["network"] != ["lo"]:
        raise ValueError("run inside an offline network namespace")

    def rotated(cases):
        for i in range(3):
            offset = i % len(cases)
            for case in cases[offset:] + cases[:offset]:
                yield case

    def checkpoint():
        args.output.write_text(json.dumps(out, indent=2) + "\n")

    def panels(root):
        for name in ("code", "chat", "paris"):
            t = json.loads((root / (name + "-mtp.json")).read_text())
            ids = list(map(int, (root / name / "tokens.txt").read_text().split()))
            yield name, (ids[: t["prompt"]], t["output"][:-1])

    qseries = dict(panels(root))
    qseries["boundary"] = (
        [0, 248319, 248046, 33, RESET, RESET, 4, RESET, 248319] + [42] * 65 + [0, 17, 5, 0, 9, 5],
        [],
    )
    qbase = root / "models"
    (raw,) = qbase.glob("Qwen4*.gguf")
    with checked(raw, MAIN_RAW) as source:
        expected = {name: original(p + g, source.fileno()) for name, (p, g) in qseries.items()}
    with checked(qbase / "main.bq4", MAIN) as f:
        out["qwen"] = []
        for cache, depth, width in rotated([(0, 1, 1), (0, 4, 1), (1, 4, 1), (1, 4, 64)]):
            out["qwen"].append(trial(lib, None, f, qseries, cache, depth, width, expected))
            checkpoint()
        # The 54-token Pups coding prompt is prior-known. It does not contain
        # any generated token from this evaluation. Include its cold cost.
        raw = (args.pups / "native/coding.u32").read_bytes()
        prime = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        out["primed_qwen"] = trial(lib, None, f, qseries, 1, 4, 64, expected, prime)
        print("Qwen checks done", flush=True)
    pups = args.pups
    pages = pups / "pages"
    checked(pages / "engram.bin", PUPS).close()
    roles = {}
    for role in ("implement", "review", "design", "test"):
        t = json.loads((pups / "roles" / (role + ".json")).read_text())
        roles[role] = (t["prefix_ids"] + t["suffix_ids"], t["generated_ids"])
    out["roles"] = []
    expected = {}
    for cache, depth, width in rotated([(-1, 4, 64), (0, 4, 64), (1, 4, 64), (1, 4, 1)]):
        out["roles"].append(trial(lib, pages, None, roles, cache, depth, width, expected))
        checkpoint()
    common = json.loads((pups / "roles/implement.json").read_text())["prefix_ids"]
    if any(v[: len(common)] != common for v, g in roles.values()):
        raise ValueError("template mismatch")
    out["primed_roles"] = trial(lib, pages, None, roles, 1, 4, 64, expected, common)
    print("Role checks done", flush=True)

    def u32(path):
        data = path.read_bytes()
        return list(struct.unpack("<%dI" % (len(data) // 4), data))

    for name, source in (
        ("log", pups / "stripe" / "16320.u32"),
        ("source", pups / "code-tests" / "5.u32"),
    ):
        long = {name: (u32(source), [])}
        out[name] = []
        expected = {}
        for cache in (-1, 1, 1, -1, -1, 1):
            out[name].append(trial(lib, pages, None, long, cache, 4, 64, expected))
            checkpoint()
            print(name, cache, "done", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("library", "qwen", "pups", "output"):
        ap.add_argument(key, type=Path)
    run(ap.parse_args())
