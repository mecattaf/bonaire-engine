"""Authenticate the verified PoP v2 Engram layout and emit per-page SHA-256 digests."""
import argparse
import hashlib
import json
from pathlib import Path

PAGE = 4096
COUNT = 128 * 8447
TABLE_SHA256 = 'fc6ae2eaaad720a062466106d746c60c4ddd0bc55825cd328f8a932cc9919cf0'
PAGES_SHA256 = '26536e3cbf20a709597c901d88dfd09eda4fa84524706e6523269c459b874388'


def prepare(directory):
    digest = hashlib.sha256()
    table = bytearray()
    with (directory / 'engram.bin').open('rb') as f:
        for _ in range(COUNT):
            page = f.read(PAGE)
            if len(page) != PAGE:
                raise ValueError('incomplete page')
            digest.update(page)
            table.extend(hashlib.sha256(page).digest())
        if f.read(1) or digest.hexdigest() != PAGES_SHA256:
            raise ValueError('wrong Engram bytes')
    result = hashlib.sha256(table).hexdigest()
    if result != TABLE_SHA256:
        raise ValueError('wrong page digest table')
    with (directory / 'pages.sha256').open('xb') as f:
        f.write(table)
    return dict(pages=COUNT, page_bytes=PAGE, engram_sha256=PAGES_SHA256,
                table_bytes=len(table), table_sha256=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    print(json.dumps(prepare(parser.parse_args().directory), indent=2))
