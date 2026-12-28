# SPDX-License-Identifier: GPL-3.0-only
"""Test adapter to the pinned tokenizer, using only the verified packaged header."""

from hashlib import sha256
import os
import subprocess

from engines.qwen4 import pack


# Native end-of-generation set for this exact GGUF. Only 248044 resets n-gram history.
EOG = frozenset((248044, 248046, 248063, 248064, 248065))


class Vocab:
    def __init__(self, path, f):
        self.tool = path.resolve(strict=True)
        pin = pack.PINS["main"]
        raw = pack.read(f.fileno(), len(pack.MAGIC), pin.header_bytes)
        if sha256(raw).hexdigest() != pin.header_sha256:
            raise ValueError("tokenizer directory mismatch")
        self.raw = raw
        if frozenset(map(int, self.call("eog", b"").splitlines())) != EOG:
            raise ValueError("unexpected native stop tokens")

    def call(self, operation, data):
        with os.fdopen(os.memfd_create("verified-vocab"), "w+b") as vf:
            vf.write(self.raw)
            # Vocabulary-only loading still validates GGUF spans. Holes take no physical pages.
            vf.truncate(pack.PINS["main"].size)
            vf.seek(0)
            return subprocess.run(
                [self.tool, str(vf.fileno()), operation],
                input=data,
                stdout=subprocess.PIPE,
                check=True,
                pass_fds=(vf.fileno(),),
            ).stdout

    def encode(self, text):
        return [int(x) for x in self.call("encode", text.encode("utf-8")).splitlines()]

    def decode(self, tokens):
        if not tokens or any(type(i) is not int or not 0 <= i < 248320 for i in tokens):
            raise ValueError("bad token IDs")
        return self.call("decode", " ".join(map(str, tokens)).encode())
