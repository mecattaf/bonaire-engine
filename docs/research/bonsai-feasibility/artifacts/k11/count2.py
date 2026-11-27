import re,sys,collections
src=open(sys.argv[1]).read().split('\n')
kern={};cur=None
for l in src:
    m=re.match(r'^([A-Za-z0-9_]+):\s+; @',l)
    if m: cur=m.group(1); kern[cur]=[]; continue
    if cur is not None:
        kern[cur].append(l)
        if l.startswith('.Lfunc_end'): cur=None
def cls(op):
    if op.startswith('v_'):
        if op.startswith('v_readfirstlane') or op.startswith('v_readlane'): return 'VALU'
        return 'VALU'
    if op.startswith('s_load') or op.startswith('s_buffer_load'): return 'SMEM'
    if op.startswith('s_waitcnt'): return 'WAIT'
    if op.startswith('s_cbranch') or op.startswith('s_branch'): return 'BR'
    if op.startswith('s_'): return 'SALU'
    if op.startswith('ds_'): return 'LDS'
    if op.startswith('buffer_load'): return 'VMEM_ld'
    if op.startswith('buffer_store'): return 'VMEM_st'
    return 'OTHER'
def body(L):
    lab={}
    for i,l in enumerate(L):
        m=re.match(r'^(\.LBB[0-9_]+):',l)
        if m: lab[m.group(1)]=i
    loops=[]
    for i,l in enumerate(L):
        m=re.search(r'\s(s_cbranch_\w+|s_branch)\s+(\.LBB[0-9_]+)',l)
        if m and m.group(2) in lab and lab[m.group(2)]<i: loops.append((lab[m.group(2)],i))
    return loops
def cnt(L,a,b):
    c=collections.Counter(); ops=collections.Counter()
    for l in L[a:b+1]:
        s=l.strip()
        if not s or s.startswith(';') or s.startswith('.') or s.endswith(':'): continue
        op=s.split()[0]
        c[cls(op)]+=1
        if op.startswith('v_'): ops[op]+=1
    return c,ops
for n in sys.argv[2:]:
    L=kern[n]; lp=body(L)
    tot,_=cnt(L,0,len(L)-1)
    print('==',n,'whole kernel',dict(tot))
    for a,b in sorted(lp,key=lambda x:x[1]-x[0]):
        c,ops=cnt(L,a,b)
        print('  loop lines',a,b,dict(c))
        print('    top VALU ops',ops.most_common(12))
    m=re.search(r'\.amdhsa_next_free_vgpr (\d+)',open(sys.argv[1]).read().split(n+':')[1] if False else '')
