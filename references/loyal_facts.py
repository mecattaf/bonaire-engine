"""An explicit, revisioned note as input to unmodified Pups. Synthetic data only."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

from references.loyal_calculator import pinned, TEMPLATE, TOK, run_model

# Names and codes are arbitrary. No people, real secrets or external data.
NAMES = ("Zelvanto","Jurpina","Norbixel","Queldaro","Vensoltu","Bricato",
         "Tarnuve","Grymbora","Vidunax","Farlimo","Hontrise","Meyzarin")
CITIES = ("Oslo","Lima","Perth","Tokyo","Boston","Paris","Berlin","Rome",
          "Cairo","London","Toronto","Lisbon")
FORMS = ("Which city hosts the main office of {}?",
         "In what city is {} based?",
         "Give the headquarters city for {}.",
         "Where would I find the head office of {}?")
MODES = ("absent","wrong_subject","current","corrected","both","all_current")


def active(i, revision):
    if not (0 <= i < len(NAMES) and revision in (1,2)):
        raise ValueError("invalid document")
    return CITIES[(i*5 + 2 + 7*(revision-1)) % len(CITIES)]


def note(i, revision):
    return f"Revision {revision}. {NAMES[i]} has its headquarters in {active(i,revision)}."


def build(revision):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE notes USING fts5(company, body)")
    db.executemany("INSERT INTO notes(rowid,company,body) VALUES(?,?,?)",
                   ((i+1,name,note(i,revision)) for i,name in enumerate(NAMES)))
    return db


def lookup(db, name):
    if not name.isascii() or not name.isalpha():
        raise ValueError("invalid synthetic subject")
    hits = db.execute("SELECT company,body FROM notes WHERE notes MATCH ? ORDER BY bm25(notes),rowid LIMIT 2",
                      ('company:"'+name+'"',)).fetchall()
    if len(hits)!=1 or hits[0][0].casefold()!=name.casefold():
        raise ValueError("missing or ambiguous company")
    return hits[0][1]


def cases():
    before, after = build(1), build(2)
    try:
        for i,name in enumerate(NAMES):
            old = lookup(before,name)
            new = lookup(after,name)
            conflict = [old,new] if i%2 else [new,old]
            docs = dict(absent=[],wrong_subject=[lookup(before,NAMES[(i+1)%len(NAMES)])],
                        current=[old],corrected=[new],both=conflict,
                        all_current=[lookup(after,n) for n in NAMES])
            for j in range(len(MODES)):
                mode = MODES[(i+j)%len(MODES)]
                revision = 2 if mode in ("corrected","both","all_current") else 1
                expected = "UNKNOWN" if mode in ("absent","wrong_subject") else active(i,revision)
                question = FORMS[i%len(FORMS)].format(name)
                content = ("Use only the supplied directory. For the requested company, use the "
                           "highest revision available. If absent reply UNKNOWN. Reply only with "
                           "the city name or UNKNOWN.\nDirectory\n"+
                           "\n".join(docs[mode])+"\nQuestion\n"+question)
                yield dict(i=i,mode=mode,expected=expected,content=content)
    finally:
        before.close()
        after.close()


def render(source):
    from jinja2 import Environment
    from tokenizers import Tokenizer
    tok = Tokenizer.from_str(pinned(source/"tokenizer.json",TOK))
    template = Environment().from_string(pinned(source/"chat_template.jinja",TEMPLATE))
    def encode(content):
        prompt = template.render(messages=[dict(role="user",content=content)], tools=[],
                                 enable_thinking=False, add_generation_prompt=True)
        return tok.encode(prompt,add_special_tokens=False).ids
    return encode,tok


def run(args):
    encode,tok = render(args.source)
    identity = dict(binary=hashlib.sha256(args.binary.read_bytes()).hexdigest(),
                    plan=hashlib.sha256(json.dumps(list(cases()),sort_keys=True).encode()).hexdigest(),
                    sqlite=sqlite3.sqlite_version, console_qualified=False,
                    scope="Strix lab. One fresh Pups process per input. No thinking. Greedy, cap 64. "
                          "Directory built in memory. All facts fictional. No persistent edits.")
    if args.resume:
        with args.out.open() as f:
            if json.loads(next(f)) != identity:
                raise ValueError("changed plan or executable")
            done = list(map(json.loads,f))
    else:
        done = []
    with args.out.open("a" if args.resume else "x") as f:
        if not args.resume:
            print(json.dumps(identity),file=f,flush=True)
        for k,case in enumerate(cases()):
            if k < len(done):
                if case != done[k]["case"]:
                    raise ValueError("mismatched prior record")
                continue
            ids = encode(case["content"])
            result = run_model(args, ids, None, hashes=True)
            out = result["ids"][:-1] if result["completed"] else result["ids"]
            answer = tok.decode(out,skip_special_tokens=False).strip()
            passed = result["completed"] and answer == case["expected"]
            record = dict(case=case,answer=answer,passed=passed,run=result)
            print(json.dumps(record),file=f,flush=True)
            print(k+1,case["mode"],passed,flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","source","cache","out"):
        p.add_argument(key,type=Path)
    p.add_argument("--resume",action="store_true")
    run(p.parse_args())
