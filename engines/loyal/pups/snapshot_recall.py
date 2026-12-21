"""Compare a 16K Jaguar CPU run and a fresh process resumed at the final query."""
import hashlib
import json
from pathlib import Path
import struct
import tempfile

from tokenizers import Tokenizer
from engines.loyal.pups.snapshot_lab import trial
from references.loyal_gpu.recall import ANSWER, prompt


def run():
    t = Tokenizer.from_file("../source/tokenizer.json")
    ids, _, boundary = prompt(t, 16378)
    data = struct.pack("<16378I", *ids)
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        path = Path(scratch) / "recall.u32"
        path.write_bytes(data)
        state = Path(scratch) / "state.bin"
        fresh = trial(path, boundary, 7, save=state)
        resumed = trial(path, boundary, 7, restore=state, digest=fresh["snapshot"]["sha256"])
    for key in ("continuation_ranks_sha256", "all_logits_sha256", "top_ids"):
        if fresh[key] != resumed[key]:
            raise ValueError(f"{key} mismatch")
    answer = t.decode(resumed["top_ids"][:6])
    return dict(scope="Strix lab CPU. One repeated-filler prompt, split before question. "
                      "Fresh includes snapshot creation. Separate process reads the snapshot. "
                      "No cache flush. Position 16384 scores the next token after the six digits.",
                executable_sha256=hashlib.sha256(Path("./test-pups").read_bytes()).hexdigest(),
                prompt_sha256=hashlib.sha256(data).hexdigest(),
                prefix_tokens=boundary, steps=7, slots=2701, console_qualified=False,
                positions=16384, expected=ANSWER, answer=answer, exact=answer == ANSWER,
                fresh=fresh, resumed=resumed)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
