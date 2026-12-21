# SPDX-License-Identifier: GPL-3.0-only
"""Inspect the pinned Loyal v2 lexical table, using existing local files only."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from engines.loyal.engram import ROWS, SHARDS, WIDTH, HEADS, TRITS, GROUP, PAGES, PAGE
from engines.loyal.storage.pages import TABLE_SHA256
from engines.loyal.plan import REVISION
from engines.loyal.prepare import SUMS
from references.loyal import _bf16
from references.loyal_trace import EOS, BASE, ngram_ids

REPO = Path(__file__).resolve().parents[1]
EV = REPO/'qualification/evidence/2026-12-21/loyal'
ROLES = ('implement', 'review', 'test', 'design')
EXAMPLES = {
    'earlier topic': ('fishing near the bank', 'cash near the bank'),
    'third token': ('near the bank', 'to the bank'),
    'prior token': ('near the bank', 'near a bank'),
    'synonym': ('blue house', 'blue home'),
    'case': (' money', ' Money'),
    'leading space': ('bank', ' bank'),
    'code whitespace': ('return x', 'return  x'),
    'unicode': ('café', 'cafe\u0301'),
    'eos': ('cash<|endoftext|>bank', 'bank'),
    'turn end': ('cash<|im_end|>bank', 'bank'),
}


def metadata(source):
    checks = (source/'SHA256SUMS').read_bytes()
    if sha256(checks).hexdigest() != SUMS:
        raise ValueError('unknown model manifest')
    hashes = {k:v for v,k in (line.split('  ',1) for line in checks.decode().splitlines())}

    def verified(name):
        buf = (source/name).read_bytes()
        if sha256(buf).hexdigest() != hashes[name]:
            raise ValueError('bad input '+name)
        return buf

    raw = verified('small.safetensors')
    begin = int.from_bytes(raw[:8],'little')+8
    tensors = json.loads(raw[8:begin])
    arrays = []
    for key in ('layer_multipliers', 'ngram_heads_vocab_sizes', 'ngram_heads_offsets'):
        item = tensors[BASE+'layers.1.ple.ple_embedding.'+key]
        start,end = item['data_offsets']
        if item['dtype'] != 'I64':
            raise ValueError('bad lexical metadata')
        arrays.append(np.frombuffer(raw[begin+start:begin+end], dtype='<i8'))
    mult, sizes, offsets = arrays
    if not (len(mult) == 3 and len(sizes) == len(offsets) == 16 and
            offsets.tolist() == [0]+np.cumsum(sizes).tolist()[:-1] and sum(sizes) <= ROWS*SHARDS):
        raise ValueError('unexpected head layout')
    return verified, arrays


def inspect_table(verified):
    # Count trits from a byte histogram, removing the unused digit at each shard end.
    packed = np.zeros(256, dtype=np.int64)
    padding = np.zeros(3, dtype=np.int64)
    scales = np.zeros(65536, dtype=np.int64)
    if TRITS*5 != ROWS*WIDTH+1:
        raise ValueError('wrong shard shape')
    for s in range(SHARDS):
        buf = verified(f'lookup/{s:03}.tern')
        if len(buf) != TRITS+2*ROWS:
            raise ValueError('wrong shard length')
        data = np.frombuffer(buf,dtype='u1',count=TRITS)
        if data.max() >= 243:
            raise ValueError('invalid base-3 byte')
        for i in range(0, TRITS, 2**20):
            packed += np.bincount(data[i:i+2**20], minlength=256)
        padding[int(data[-1])//81] += 1
        scales += np.bincount(np.frombuffer(buf,dtype='<u2',offset=TRITS),minlength=65536)
    digits = np.array([[(b//3**j)%3 for j in range(5)] for b in range(256)])
    counts = [int(packed @ (digits==n).sum(axis=1)-padding[n]) for n in range(3)]
    p = np.array(counts)/sum(counts)
    scale = np.arange(65536,dtype='<u2').view('<f2')
    if sum(counts) != ROWS*WIDTH*SHARDS or not np.isfinite(scale[scales!=0]).all():
        raise ValueError('invalid table statistics')
    return dict(trits=counts, trit_fractions=p.tolist(),
                marginal_bits_per_trit=round(float(-p @ np.log2(p)),7),
                code_bytes=int(packed.sum()), distinct_code_bytes=int(np.count_nonzero(packed)),
                scales_bytes=int(scales.sum())*2, scales_distinct_bits=int(np.count_nonzero(scales)),
                scales_zero=int(scales[scale==0].sum()), scales_negative=int(scales[scale<0].sum()),
                scale_min=float(scale[scales!=0].min()), scale_max=float(scale[scales!=0].max()))


def page_id(row):
    shard, local = divmod(row, ROWS)
    return shard*PAGES + local//GROUP


def vector(fd, hashes, rows):
    """Read authenticated pages. Return only pre-projection values for comparing examples."""
    values = []
    for row in rows:
        index = page_id(row)
        fd.seek(index*PAGE)
        buf = fd.read(PAGE)
        if len(buf) != PAGE or sha256(buf).digest() != hashes[32*index:32*(index+1)]:
            raise ValueError('bad page')
        local = row % ROWS
        phase = local*WIDTH % 5
        offset = (local*WIDTH)//5 - ((local//GROUP)*GROUP*WIDTH)//5
        scale = np.frombuffer(buf,dtype='<f2',count=1,offset=PAGE-2*GROUP+2*(local%GROUP))
        trits = [buf[offset+i//5]//(3**(i%5))%3-1 for i in range(phase, phase+WIDTH)]
        values.extend(_bf16(np.asarray(trits,dtype='f4')*max(float(scale[0]), 1e-8)))
    return np.asarray(values, dtype='f8')


def examples(pages, encode, params):
    hashes = (pages/'pages.sha256').read_bytes()
    if sha256(hashes).hexdigest() != TABLE_SHA256:
        raise ValueError('unknown page checksum table')
    result = {}
    with (pages/'engram.bin').open('rb') as fd:
        for name, pair in EXAMPLES.items():
            tokens = [encode(s) for s in pair]
            rows = [ngram_ids(t,*params)[-1].tolist() for t in tokens]
            a,b = [vector(fd,hashes,ids) for ids in rows]
            same = [x == y for x,y in zip(*rows,strict=True)]
            result[name] = dict(texts=pair, token_ids=tokens, final_rows=rows,
                                pair_matches=sum(same[:8]), triple_matches=sum(same[8:]),
                                cosine_before_gate=round(float(a@b/(np.linalg.norm(a)*np.linalg.norm(b))),6))
    return result


def page_requests(rows, prompt):
    # Model the exact 2048 set, 4-way round-robin row cache of records.c.
    cache = [deque(maxlen=4) for _ in range(2048)]
    def bucket(row):
        return cache[((row*2654435761)&0xffffffff) >> 21]
    tokens = rows.tolist()
    groups = [tokens[i:min(i+64,prompt)] for i in range(0,prompt,64)]
    groups += [[token] for token in tokens[prompt:]]
    batches = []
    for group in groups:
        missed = [row for token in group for row in token if row not in bucket(row)]
        order = sorted(missed,key=page_id)
        batches.append(list(dict.fromkeys(map(page_id,order))))
        for row in order:
            if row not in bucket(row):
                bucket(row).append(row)
    return batches


def sequence(ids, params, prompt):
    rows = ngram_ids(ids,*params)
    histories = []
    older = prev = EOS
    for current in ids:
        histories.append((older,prev,current))
        older,prev = (EOS,EOS) if current == EOS else (prev,current)
    pairs = len({key[1:] for key in histories})
    triples = len(set(histories))
    distinct = [len(set(col)) for col in rows.T]
    batches = page_requests(rows,prompt)
    n = (prompt+63)//64
    return dict(tokens=len(ids), prompt=prompt, unique_pairs=pairs, unique_triples=triples,
                distinct_rows=sum(distinct), distinct_rows_by_head=distinct,
                full_signature_aliases=triples-len(set(map(tuple,rows.tolist()))),
                aliases_by_head=[target-have for target,have in zip([pairs]*8+[triples]*8,distinct)],
                unique_pages=len({page_id(row) for row in rows.flatten().tolist()}),
                prompt_page_requests=sum(map(len,batches[:n])),
                prompt_unique_pages=len(set().union(*batches[:n])),
                decode_page_requests=sum(map(len,batches[n:])),
                full_page_bytes=PAGE*sum(map(len,batches)))


def vocabulary_sweep(tok, params):
    # Controlled enumeration. A fixed history, every registered ID once.
    # This measures aliasing for that history only. It is not a language corpus.
    prior = tok.encode('near the',add_special_tokens=False).ids
    if len(prior) != 2:
        raise ValueError('changed tokenizer context')
    ids = np.asarray(sorted(set(tok.get_vocab().values())),dtype=np.int64)
    mult,sizes,offsets = params
    mixed = (ids*mult[0]) ^ (prior[1]*mult[1])
    tri = mixed ^ (prior[0]*mult[2])
    if len(np.unique(mixed)) != len(ids) or len(np.unique(tri)) != len(ids):
        raise ValueError('nonunique mixed integers under fixed history')
    heads = []
    for j in range(HEADS):
        raw = mixed if j < 8 else tri
        bucket = raw%sizes[j]+offsets[j]
        _,counts = np.unique(bucket,return_counts=True)
        heads.append(dict(used=len(counts), aliases=len(ids)-len(counts),
                          max_ids_per_row=int(counts.max()),
                          colliding_pairs=int((counts*(counts-1)//2).sum())))
    return dict(prior=prior, registered_ids=len(ids), heads=heads)


def study(root):
    import tokenizers
    source = root/'source'
    verified,params = metadata(source)
    mult,sizes,offsets = params
    tokenizer = verified('tokenizer.json')
    tok = tokenizers.Tokenizer.from_str(tokenizer.decode())
    def encode(text):
        return tok.encode(text, add_special_tokens=False).ids

    corpus = {}
    for kind,files in {
        'source': ['engines/loyal/'+p for p in ('bank.c','storage/records.c','storage/nfs.c',
                                                  'storage/native_aio.h')],
        'technical_docs': [f'docs/PUPS-{p}.md' for p in ('AIO','STORAGE','SKY2','INDEX')],
    }.items():
        text = '\n'.join((REPO/file).read_text() for file in files)
        ids = encode(text)
        corpus[kind] = dict(files=files, sha256=sha256(text.encode()).hexdigest(),
                            **sequence(ids,params,len(ids)))
    legal = encode(verified('LICENSE').decode())
    code = encode('\n'.join((REPO/file).read_text() for file in corpus['source']['files']))
    n = min(len(legal),len(code))
    matched = {k:sequence(values[:n],params,n)
               for k,values in [('code',code),('english_license',legal)]}
    native = json.loads((EV/'native/final.json').read_text())
    roles = {}
    for role in ROLES:
        data = json.loads((EV/'roles'/f'{role}.json').read_text())
        prompt = data['prefix_ids']+data['suffix_ids']
        item = sequence(prompt+data['generated_ids'],params,len(prompt))
        if item['full_page_bytes'] != native['roles'][role]['engram_bytes']:
            raise ValueError('role page traffic differs from native')
        roles[role] = item
    lexical = dict(multipliers=mult.tolist(), head_sizes=sizes.tolist(), offsets=offsets.tolist(),
                   addressed=int(sizes.sum()), padding=int(ROWS*SHARDS-sizes.sum()))
    return dict(scope='LoyalAI v2 original lexical rows only. Offline Strix, no PS4 or quality inference.',
                revision=REVISION, tokenizer_package=tokenizers.__version__,
                tokenizer_sha256=sha256(tokenizer).hexdigest(), normalizer=json.loads(tokenizer)['normalizer'],
                eos_id=json.loads(verified('config.json'))['text_config']['eos_token_id'],
                generation_ends=json.loads(verified('generation_config.json'))['eos_token_id'],
                metadata=lexical, examples=examples(root/'pages', encode, params),
                vocabulary_sweep=vocabulary_sweep(tok,params), corpus=corpus, matched_lengths=matched, roles=roles,
                table=inspect_table(verified))


if __name__ == '__main__':
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
