# Reusing verified experts between different PS4 jobs

These are route counts from Strix replay on 22 December 2026. They measure no hardware throughput. The three recorded native traces fix the requested experts. No target tokens or future routes enter the seed. I denotes implementation (148 prompt positions), R review (164), and C coding (54). Each has seven feedback positions. The two longer prompts share a template. Coding tests a change of template. Three traces cannot establish generality.

## Decision

* Reuse verified, unmodified expert entries across legitimate consecutive jobs with the same model revision. Release request-specific state separately. The implementation and review cases save 32–35% of target bank reads. The gain comes mainly in the prompt.
* Compare unchanged cache ages against resetting the age of all permanent GPU entries to the current route counter at a retired request boundary. Keep LRU order. After implementation, reset drops review victim readbacks from 1,799 to 1,238 but feedback reads rise 363 to 407. The reverse order drops victim readbacks from 1,535 to 814 while feedback reads rise 354 to 365. In the shorter coding trace reset eliminates readbacks at the expense of 3,505–4,090 additional writes. Measure both costs on-device.
* Avoid paying to preload all 3,998 slots during a cold request. It raises total bank work in every pair. A donor’s first 320 experts could move first-step latency before the request when a known template recurs. Those experts cover only 89 of 320 requests for the different coding template. Never force a donor's routes onto the new target.

## Work counts

The baseline uses 1,950 permanent GPU slots, eight transient slots, 2,048 host slots and age 64. Each record weighs 850,688 bytes. The first-step column is a subset of the prompt. Total counts seed plus prompt and feedback bank fills. Victim reads and GPU writes cover only the target. Timing also depends on NFS, authentication overlap and the cost of reading write-combined mappings. Maintain all digest and device visibility checks.

* **cold** starts empty.
* **first** preloads only the first donor position into GPU.
* **top** preloads the 1,950 highest-frequency donor experts into GPU.
* **all** adds the next 2,048 to the ordinary host queue. Ties use ascending flattened ID. Most frequent are newest.
* **hold** preserves the cache for a donor job already requested and completed. **reset** preserves it while refreshing GPU ages. Their incremental seed cost is zero. Running a donor solely as warmup would cost 6,781 bank reads for I or 7,450 for R.

| Pair | Mode | Seed | First step | Prompt | Feedback | Total | Prompt victim reads | Feedback victim reads | GPU writes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I→R | cold | 0 | 320 | 7087 | 363 | 7450 | 1256 | 34 | 20478 |
| I→R | first | 320 | 0 | 6791 | 374 | 7485 | 1304 | 34 | 19910 |
| I→R | top | 1950 | 214 | 5188 | 404 | 7542 | 1169 | 40 | 18009 |
| I→R | all | 3998 | 88 | 4433 | 406 | 8837 | 1169 | 39 | 17998 |
| I→R | hold | 0 | 128 | 4693 | 363 | 5056 | 1764 | 35 | 18499 |
| I→R | reset | 0 | 128 | 4550 | 407 | 4957 | 1199 | 39 | 19381 |
| R→I | cold | 0 | 320 | 6427 | 354 | 6781 | 994 | 46 | 18863 |
| R→I | first | 320 | 0 | 6128 | 353 | 6801 | 1058 | 42 | 18272 |
| R→I | top | 1950 | 220 | 4562 | 346 | 6858 | 857 | 40 | 15702 |
| R→I | all | 3998 | 116 | 3880 | 346 | 8224 | 857 | 38 | 15687 |
| R→I | hold | 0 | 144 | 4028 | 354 | 4382 | 1498 | 37 | 16958 |
| R→I | reset | 0 | 144 | 4007 | 365 | 4372 | 774 | 40 | 17041 |
| I→C | cold | 0 | 320 | 2919 | 104 | 3023 | 0 | 0 | 5226 |
| I→C | first | 320 | 231 | 2747 | 100 | 3167 | 0 | 0 | 5139 |
| I→C | top | 1950 | 179 | 1953 | 77 | 3980 | 0 | 0 | 10192 |
| I→C | all | 3998 | 104 | 1509 | 77 | 5584 | 0 | 0 | 10192 |
| I→C | hold | 0 | 128 | 1679 | 77 | 1756 | 700 | 195 | 6521 |
| I→C | reset | 0 | 128 | 1679 | 77 | 1756 | 0 | 0 | 10611 |
| R→C | cold | 0 | 320 | 2919 | 104 | 3023 | 0 | 0 | 5226 |
| R→C | first | 320 | 231 | 2747 | 100 | 3167 | 0 | 0 | 5139 |
| R→C | top | 1950 | 176 | 1986 | 76 | 4012 | 0 | 0 | 10412 |
| R→C | all | 3998 | 103 | 1530 | 76 | 5604 | 0 | 0 | 10412 |
| R→C | hold | 0 | 122 | 1597 | 82 | 1679 | 760 | 139 | 6617 |
| R→C | reset | 0 | 122 | 1597 | 82 | 1679 | 0 | 0 | 10122 |

## Reproduction

Run from the staged checkout on Strix with Python 3 -IB. The script reuses the qualification model in batches.py. Pass the native route directory as the first argument. The SHA-256 digests below identify the coding, review and implementation traces, in order.

```
98633d8e785f67967e72b13ebfad8e3ad0a9011a413b14d070360c1ec978c011
54a220a2d1da059235e3603b78630f697133fdf9eead16f6da612ef8bae9d2b5
8f707e501043322bb10835951f84c14c2c3214b34c7d33c3aac5cae9e2232f17
```

```python
from collections import Counter
import sys, pathlib
sys.path.insert(0,"qualification/pups_check")
import batches as b
root=pathlib.Path(sys.argv[1])
traces=[b.ordered((root/(name+".routes")).read_bytes(),n) for name,n in zip(("coding","review","role-implement"),(61,171,155))]
def allids(rows):
    return [l*256+i for p,l,*ids in rows for i in ids]

for src, dst in [(2,1), (1,2), (2,0), (1,0)]:
    donor = traces[src]
    for mode in ('cold','first','top','all','hold','reset'):
        c=b.Cache()
        if mode in ('hold','reset'):
            for r in donor:
                c.visit(r)
            if mode=='reset':
                for k in c.gpu:
                    c.gpu[k] = c.tick
        if mode in ('first','top','all'):
            freq=Counter(allids(donor[:40] if mode=='first' else donor))
            rank=sorted(freq,key=lambda k:(-freq[k],k))
            for k in reversed(rank[:b.GPU]):
                c.gpu[k]=0
            if mode=='all':
                for k in reversed(rank[b.GPU:b.GPU+b.HOST]):
                    c.host[k]=None
        seed_reads=0 if mode in ('hold','reset') else len(c.gpu)+len(c.host)
        events=[c.visit(r) for r in traces[dst]]
        def fills(e): return sum(x[0] for x in e)
        p,f=events[:-280],events[-280:]
        cols=['CRI'[src]+'→'+'CRI'[dst],mode,
              seed_reads,fills(events[:40]),fills(p),fills(f),seed_reads+fills(events),
              sum(x[2] for x in p),sum(x[2] for x in f),sum(x[0]+x[1] for x in events)]
        print('| '+' | '.join(map(str,cols))+' |')
```
