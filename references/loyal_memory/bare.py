"""An unaided single-call gate. Same old and new signatures, short request, no reference."""
from argparse import Namespace
import json
from pathlib import Path
from references.loyal_calculator import run_model
from references.loyal_facts import render
from references.loyal_memory import procedure as p


def prompt(c,style="bare"):
    if style=="compact":
        return (f"Preserve parameter bindings. Reply only with a Python call, no labels or Markdown.\n"
                f"OLD {c.call(c.old)}\nNEW {c.call(c.new)}\nUpdate {c.call(c.args)}")
    if style!="bare":
        raise ValueError("unrecognized prompt")
    return (f"OLD {c.call(c.old)}\nNEW {c.call(c.new)}\nCALL {c.call(c.args)}\n"
            "Preserve argument bindings. Reply only with the updated call.")


def run(out,style="bare"):
    args=Namespace(binary=Path("./test-pups"),source=Path("../source"),cache=Path(".."))
    if p.sha(args.binary)!=p.BINARY:
        raise ValueError("use the pinned offline binary")
    encode,tok=render(args.source)
    with out.open("x") as f:
        print(json.dumps(dict(binary=p.BINARY,style=style,console_qualified=False,
                              scope="Unaided, cold Strix greedy v2, no retrieval or example.")),file=f)
        for c in p.CASES:
            ids=encode(prompt(c,style))
            if len(ids)>96:
                raise ValueError("budget")
            result=run_model(args,ids,None,hashes=True)
            generated=result["ids"][:-1] if result["completed"] else result["ids"]
            text=tok.decode(generated,skip_special_tokens=False).strip()
            grade=p.grade(c,text,result["completed"])
            print(json.dumps(dict(arm=style,name=c.name,text=text,grade=grade,run=result)),file=f,flush=True)
            print(c.name,len(ids),grade,flush=True)


if __name__=="__main__":
    import sys
    run(Path(sys.argv[1]),*sys.argv[2:])
