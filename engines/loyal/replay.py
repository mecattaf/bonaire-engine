"""Feed a short JSONL route trace to the native host prefill test."""
import argparse
import json
from pathlib import Path
import subprocess

from engines.loyal.plan import report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('test', type=Path)
    parser.add_argument('cache', type=Path)
    parser.add_argument('trace', type=Path)
    args = parser.parse_args()
    tokens = [json.loads(row) for row in args.trace.read_text().splitlines()]
    if not 1 <= len(tokens) <= 256:
        parser.error('expected 1..256 tokens')
    report(tokens)  # validate all IDs, layer and top-k dimensions
    data = bytes(e for token in tokens for layer in token for e in layer)
    subprocess.run([args.test.resolve(), args.cache], input=data, check=True)


if __name__ == '__main__':
    main()
