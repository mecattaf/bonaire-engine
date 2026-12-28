# SPDX-License-Identifier: GPL-3.0-only
"""Isolated image-to-DocLang test. The encoder exits before decoder admission."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from engines.docling.decode import BATCH, run
from engines.common.local_files import check_directory, require_regular_local


def page(args):
    check_directory(args.work)
    with args.image.open("rb") as f:
        require_regular_local(f.fileno())
        expected = file_digest(f, "sha256").hexdigest()
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=args.work) as temp:
        vision = Path(temp) / "features"
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "engines.docling.reference",
                args.model,
                vision,
                args.image,
                "--mode",
                "vision",
                "--limit",
                str(args.steps),
                *(["--single-tile"] if args.single_tile else []),
            ],
            stdout=subprocess.DEVNULL,
            check=True,
        )
        ready = time.monotonic()
        result = run(argparse.Namespace(vision=vision, stem=args.image.stem, **vars(args)))
        if result["image_sha256"] != expected:
            raise ValueError("image changed during encoding")
        result["encoder_process_seconds"] = ready - start
        result["total_seconds"] = time.monotonic() - start
        return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("image", type=Path)
    p.add_argument(
        "--single-tile", action="store_true", help="limit the IBM processor to one 512 px tile"
    )
    p.add_argument("--steps", type=int, default=200)
    p.add_argument(
        "--stage-images", action="store_true", help="upload at most eight image rows per plane"
    )
    p.add_argument("--width", type=int, default=BATCH)
    p.add_argument("--modules", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True, help="local temporary parent")
    print(json.dumps(page(p.parse_args()), indent=2))
