"""Replay the three-history policy against the same cold reference logits."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from engines.loyal.pups.branches_lab import ROLES, trial


def run(evidence):
    ref=json.loads((evidence/"cycles/snapshot.json").read_text())
    files=[Path(f"role-{r}.u32") for r in ROLES]
    controls=[]
    for r in ROLES:
        row=ref["roles"][r]["fresh"]
        controls.append(dict(scores_sha256=row["all_logits_sha256"],ranks=row["continuation_ranks_sha256"]))
    result=dict(binary=sha256(Path("test-profile").read_bytes()).hexdigest(),
                scope="Strix lab. One four-role stream, last role changes policy.",
                order=ROLES,console_qualified=False)
    for i,tag in enumerate(["switch","feedback"]):
        batch=trial(files,ref["prefix_tokens"],ref["steps"],controls,profile=i)
        result[tag]=batch
        print(tag,batch["expert_bytes"],flush=True)
    return result


if __name__=="__main__":
    data=run(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(data,f,indent=2)
        f.write("\n")
