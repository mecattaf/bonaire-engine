"""Strix only. Compare native packets with the Python GPU graph and authenticated pages."""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import platform
import time

from engines.loyal.engram import GROUP, PAGES, ROWS
from engines.loyal.storage.workload import ROLES, SMALL
from references.loyal_gpu.step import records
from references.loyal_trace import BASE, Dense, EOS, ngram_ids


class History(c.Structure):
    _fields_ = [('prev', c.c_uint32), ('older', c.c_uint32)]


class Stats(c.Structure):
    _fields_ = [(name, c.c_uint64) for name in
                ('batches', 'reads', 'logical', 'submitted', 'fetch', 'verify_copy')]
    _fields_ += [('memory_alignment', c.c_uint32), ('offset_alignment', c.c_uint32)]


def load(path):
    lib = c.CDLL(str(path.resolve()))
    lib.loyal_storage_open_pages.argtypes = [c.c_char_p, c.c_int, c.c_int, c.c_uint]
    lib.loyal_storage_open_pages.restype = c.c_void_p
    lib.loyal_storage_enable_row_cache.argtypes = [c.c_void_p]
    lib.loyal_storage_close.argtypes = [c.c_void_p]
    lib.loyal_storage_close.restype = None
    lib.loyal_storage_stats.argtypes = [c.c_void_p]
    lib.loyal_storage_stats.restype = c.POINTER(Stats)
    lib.loyal_ngram_ids.argtypes = [c.POINTER(History), c.c_uint32, c.POINTER(c.c_uint32)]
    lib.loyal_records.argtypes = [c.c_void_p, c.POINTER(History), c.POINTER(c.c_uint32),
                                  c.c_size_t, c.POINTER(c.c_ubyte)]
    return lib


def verify(lib, handle, dense, fd, tokens, params, generated=48):
    ids = ngram_ids(tokens, *params)
    h = History(EOS, EOS)
    for token, expected in zip(tokens, ids):
        actual = (c.c_uint32 * 16)()
        if lib.loyal_ngram_ids(c.byref(h), token, actual) or list(actual) != expected.tolist():
            raise ValueError('lexical ID mismatch')
    # This calls the actual CPU packet producer from the Strix GPU graph.
    ref = b''.join(records(dense, fd, tokens[:i + 1]).tobytes() for i in range(len(tokens)))
    checks = []
    for group, cached in ((1, False), (8, False), (64, False), (1, True)):
        if cached and lib.loyal_storage_enable_row_cache(handle):
            raise ValueError('failed to enable verified row cache')
        history = History(EOS, EOS)
        packet = bytearray()
        stats = lib.loyal_storage_stats(handle).contents
        start = (stats.reads, stats.submitted, stats.fetch, stats.verify_copy)
        expected_reads = elapsed = 0
        prefill_reads = None
        for i in range(0, len(tokens), group):
            if i == len(tokens) - generated:
                prefill_reads = stats.reads - start[0]
            seq = tokens[i:i + group]
            expected_reads += len({r // ROWS * PAGES + (r % ROWS) // GROUP
                                   for r in ids[i:i + group].flatten().tolist()})
            src = (c.c_uint32 * len(seq))(*seq)
            out = (c.c_ubyte * (512 * len(seq)))()
            before = time.monotonic_ns()
            if lib.loyal_records(handle, c.byref(history), src, len(seq), out):
                raise ValueError('native read refused')
            elapsed += time.monotonic_ns() - before
            packet.extend(bytes(out))
        reads = stats.reads - start[0]
        if (packet != ref or bytes(history) != bytes(h) or reads > expected_reads or
                (not cached and reads != expected_reads) or
                stats.submitted - start[1] != reads * 4096):
            raise ValueError('record, history or I/O mismatch')
        checks.append(dict(chunk=group, cached=cached, page_reads=reads, submitted_bytes=reads * 4096,
                           decode_reads=reads-prefill_reads if group == 1 and generated else None,
                           fetch_ns=stats.fetch-start[2], verify_copy_ns=stats.verify_copy-start[3],
                           call_ns=elapsed))
    return dict(tokens=len(tokens), rows=ids.size, packet_bytes=len(ref),
                packet_sha256=hashlib.sha256(ref).hexdigest(),
                id_mismatches=0, packet_mismatches=0, checks=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('lib', 'source', 'pages', 'roles'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    if platform.node() != 'strix-coordinator':
        raise SystemExit('Strix packet comparison only')
    with (args.source / 'small.safetensors').open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != SMALL:
            raise ValueError('bad ngram metadata')
    dense = Dense(args.source)
    params = [dense.get(BASE + 'layers.1.ple.ple_embedding.' + k) for k in
              ('layer_multipliers', 'ngram_heads_vocab_sizes', 'ngram_heads_offsets')]
    lib = load(args.lib)
    runs = {}
    with (args.pages / 'engram.bin').open('rb') as f:
        for role in (*ROLES, 'boundaries'):
            if role == 'boundaries':
                tokens = [0, 248319, 248046, 33, EOS, EOS, 4, EOS, 248319] + [42] * 65
                generated = 0
            else:
                data = json.loads((args.roles / f'{role}.json').read_text())
                tokens = data['prefix_ids'] + data['suffix_ids'] + data['generated_ids']
                generated = len(data['generated_ids'])
            handle = lib.loyal_storage_open_pages(bytes(args.pages), 0, 1, 4)
            if not handle:
                raise ValueError('failed to open authenticated pages')
            try:
                runs[role] = verify(lib, handle, dense, f.fileno(), tokens, params, generated)
            finally:
                lib.loyal_storage_close(handle)
    print(json.dumps(dict(runs=runs, console_qualified=False,
                          description='Strix local buffered POSIX reads with four participants. '
                                      'Python reference reads first. Full recorded sequences '
                                      'including generated tokens are known in advance. '
                                      'Multi-token groups apply to prefill or replay only.'), indent=2))


if __name__ == '__main__':
    main()
