"""Wave64 lab comparison of the optional fusion and existing two-stage path.

Pass gfx1151 build directories in projection, activation, fusion order,
then the donor and prepared cache directories. The PS4 binary is never run.
"""
import argparse
from contextlib import ExitStack
import ctypes
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from kernels.loyal import check_hip as control


def compare(hip, activation, fused, donor, cache):
    pack, planes = control.read_planes(donor)
    arena = control.slots(cache)
    bo = hip.buffer(arena)
    lut = hip.buffer(control.f32(cache, 'steps.f32', 4 * 81 * 4))
    x = np.random.default_rng(2048).standard_normal((1, 2048)).astype(np.float32)
    gate_up, ref, gate_case = control.projection(hip, pack, planes, cache, bo, lut,
                                                 hip.buffer(x), x, False)
    signs = hip.buffer(control.f32(cache, 'signs-512.f32', 512))
    separate = np.full((8, 512), np.nan, dtype=np.float32)
    combined = separate.copy()
    hidden, a, b = [hip.buffer(separate) for _ in range(3)]
    activation.launch('loyal_silu_up', 16, 256, [gate_up, hidden])
    hip.launch('loyal_fwht', 8, 256, [hidden, signs, a, ctypes.c_uint(1)])
    fused.launch('loyal_silu_fwht', 8, 256, [gate_up, signs, b])
    hip.read(a, separate)
    hip.read(b, combined)

    # Independent weight-side decode from the donor, followed by a dense
    # FP64 Hadamard matrix. This comparison includes gate/up GEMV error.
    gate, up = np.split(ref, 2, axis=1)
    h = np.ones((1, 1))
    for _ in range(9):
        h = np.block([[h, h], [h, -h]])
    expected = ((gate / (1 + np.exp(-gate)) * up) @ (h / np.sqrt(512))) * pack['signs']['512']
    return dict(layer=0, experts=control.IDS, gate_case=gate_case,
                slots_sha256=hashlib.sha256(arena).hexdigest(),
                standalone_vs_fp64=control.compare(separate, expected),
                fused_vs_fp64=control.compare(combined, expected),
                fused_vs_standalone=control.compare(combined, separate),
                identical_bits=combined.tobytes() == separate.tobytes(),
                probe='external input vector, eight real routed experts',
                console_qualified=False, timing_measured=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labs', type=Path, nargs=3)
    parser.add_argument('donor', type=Path)
    parser.add_argument('cache', type=Path)
    args = parser.parse_args()
    sources = [HERE.parent / 'loyal/pups.cl', HERE.parent / 'loyal-activation/activation.cl',
               HERE / 'fused.cl']
    with ExitStack() as stack:
        devices, manifests = [], []
        for lab, source in zip(args.labs, sources, strict=True):
            device = control.Hip()
            stack.callback(device.close)
            manifests.append(control.load(device, lab, source))
            devices.append(device)
        report = compare(*devices, args.donor, args.cache)
        report.update(device=devices[0].name, lab_manifests_sha256=manifests,
                      check_sha256=control.digest(Path(__file__)),
                      control_sha256=control.digest(Path(control.__file__)))
        print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
