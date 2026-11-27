MiB=1048576
RAM_MAP=8174.039  # loader E820 ordinary RAM before carveout
HIGH=0x17f000000/MiB  # high region from 4 GiB
def R(c):  # kernel reserved, fit to Belize c=2048 boot (226.855 MiB at 6126.035 MiB RAM)
    return 131.136 + (RAM_MAP-c)/64
O=400.0  # OS runtime budget (kernel dynamic + userspace + free floor), INFERRED
def kvram(mapped_mib): # kernel BOs in VRAM: PTs 2 MiB/GiB mapped + GART 1 + rings/MQD/IB/fw 8 + fbdev 8
    return 17 + 2*mapped_mib/1024
print("high region MiB", HIGH, "low RAM", RAM_MAP-HIGH)
print("JUPI check c=1024 R=", R(1024), "measured 245.52")
# models
m27=dict(payload=5982713856/MiB, emb=278118400/MiB, head=278118400/MiB, kvtok=65536, state=144+5.625, mtp=238983168/MiB, mtpkv=4096)
m9=dict(payload=1986447360/MiB, emb=222494720/MiB, head=222494720/MiB, kvtok=32768, state=48+2.25, mtp=258557952/MiB, mtpkv=4096)
orn=dict(payload=5501.86, emb=545.62, head=795.70, kvtok=32768, state=50.25, mtp=143.99, mtpkv=4096)
def ws27(ctx): return {16384:60,24576:65,32768:70}[ctx]
def ws9(ctx): return {16384:40,32768:48,65536:64}.get(ctx,40)
def need(m,ctx,ws,emb_res, mtp=False):
    w = m['payload'] - (0 if emb_res else m['emb']) - (0)
    kv = m['kvtok']*ctx/MiB
    tot = w + kv + m['state'] + ws
    return w,kv,tot
for name,m,wsf,ctxs in [("27B",m27,ws27,[16384,24576,32768]),("9B",m9,ws9,[16384,32768,65536])]:
    for ctx in ctxs:
        for er in (True,False):
            w,kv,tot=need(m,ctx,wsf(ctx),er)
            print(f"{name} ctx={ctx} emb_res={er} weights={w:.1f} kv={kv:.1f} state={m['state']:.2f} ws={wsf(ctx)} GPUtotal={tot:.1f}")
# design A physical: c=128
def designA(tot,c=128):
    ram=RAM_MAP-c; r=R(c); memtotal=ram-r; kv=kvram(tot)
    margin = memtotal - O - tot
    return ram,r,memtotal,kv,margin
for name,m,wsf,ctxs in [("27B",m27,ws27,[16384,24576,32768]),("9B",m9,ws9,[16384,32768,65536])]:
    for ctx in ctxs:
        for er in (True,False):
            w,kv,tot=need(m,ctx,wsf(ctx),er)
            for c in (64,128):
                ram,r,mt,kvr,mg=designA(tot,c)
                print(f"A c={c} {name} {ctx} emb_res={er}: RAM {ram:.1f} R {r:.1f} MemTotal {mt:.1f} GTT need {tot:.1f} kernelVRAM {kvr:.1f} (fits c? {kvr<=c}) margin after O=400: {mg:.1f}")
print("=== designs B/C for 27B (embedding streamed unless noted)")
def designs(m, ctx, ws, emb_res=False, extra=0.0, kvextra=0.0):
    w = m['payload'] - (0 if emb_res else m['emb'])
    kv = m['kvtok']*ctx/MiB + kvextra
    st = m['state']
    out={}
    for name,c in (("A64",64),("A128",128),("B4096",4096),("C6016",6016),("C6128",6128)):
        tot = w+kv+st+ws+extra
        kb = kvram(tot)
        vu = c - kb
        if c<=128:
            gtt = tot; vram_used=kb
        else:
            # VRAM priority: state, workspace, extra, weights, then KV
            rem = vu
            put_state=min(st,rem); rem-=put_state
            put_ws=min(ws+extra,rem); rem-=put_ws
            put_w=min(w,rem); rem-=put_w
            put_kv=min(kv,rem); rem-=put_kv
            gtt = (st-put_state)+(ws+extra-put_ws)+(w-put_w)+(kv-put_kv)
            vram_used = c - rem
        ram=RAM_MAP-c; r=R(c); mt=ram-r
        margin = mt - O - gtt
        out[name]=(c,ram,r,mt,gtt,kb,margin)
    return out
for ctx in (16384,24576,32768):
    for er in (False,True):
        o=designs(m27,ctx,ws27(ctx),er)
        for k,v in o.items():
            print(f"27B {ctx} embres={er} {k}: c={v[0]} RAM={v[1]:.1f} R={v[2]:.1f} MemTotal={v[3]:.1f} GTT={v[4]:.1f} kernVRAM={v[5]:.1f} margin={v[6]:.1f}")
print("=== shared prefix 27B: 16K prefix + 2 continuations x 512 tokens, 2 writable states (+1 kept prefix state)")
for keep in (0,1):
    for er in (False,True):
        extra_state = m27['state']*(1+keep)  # second branch state (+ optional kept prefix state)
        o=designs(m27,16384,ws27(16384)+10,er,extra=extra_state,kvextra=2*512*65536/MiB)
        print("keep_prefix_state",keep,"embres",er, {k:round(v[6],1) for k,v in o.items()}, "GPU total", round(m27['payload']-(0 if er else m27['emb'])+1024+64+m27['state']*(2+keep)+70,1))
print("=== 27B MTP d=2, Garlic-style replay commit (no state planes): block + MTP KV + 10 MiB replay buffers + 35 MiB draft-row table when embedding streamed")
for er in (False,True):
    extra = m27['mtp'] + 10 + (0 if er else 32768*1120/MiB)
    o=designs(m27,16384,ws27(16384)+10,er,extra=extra,kvextra=16384*4096/MiB)
    print("embres",er,{k:round(v[6],1) for k,v in o.items()})
print("=== 27B MTP d=2 with 2 snapshot planes (Prism Vulkan style)")
for er in (False,True):
    extra = m27['mtp'] + 2*m27['state'] + (0 if er else 32768*1120/MiB)
    o=designs(m27,16384,ws27(16384)+10,er,extra=extra,kvextra=16384*4096/MiB)
    print("embres",er,{k:round(v[6],1) for k,v in o.items()})
print("=== 9B sessions in design A c=128: budget = MemTotal - O")
mt = RAM_MAP-128-R(128); bud = mt-O
for ctx in (16384,32768,65536):
    for er in (False,True):
        base = m9['payload']-(0 if er else m9['emb']) + ws9(ctx)
        per = m9['kvtok']*ctx/MiB + m9['state']
        n = int((bud-base)//per)
        print(f"9B ctx {ctx} embres {er}: budget {bud:.1f} base {base:.1f} per-session {per:.2f} sessions {n}")
    # shared prefix branches
for er in (False,True):
    base = m9['payload']-(0 if er else m9['emb']) + 40 + 512
    per = 1024*32768/MiB + m9['state']
    print("9B shared 16K prefix, branches with 1K suffix:", int((bud-base)//per))
print("=== 9B in 7 GiB (7168) budget for comparison")
for ctx in (16384,32768,65536):
    base = m9['payload']-m9['emb']+ws9(ctx); per=m9['kvtok']*ctx/MiB+m9['state']
    print(ctx, int((7168-base)//per))
print("=== 9B in c=3072 and c=4096 VRAM only")
for c in (3072,4096):
    for ctx in (16384,32768):
        for er in (True,False):
            tot = m9['payload']-(0 if er else m9['emb'])+m9['kvtok']*ctx/MiB+m9['state']+ws9(ctx)
            print(c,ctx,er,round(tot,1),"kern",round(kvram(tot),1),"slack",round(c-kvram(tot)-tot,1))
print("=== Ornith Q4_K_M official")
for ctx in (16384,32768):
    for er in (False,True):
        w = orn['payload']-orn['mtp']-(0 if er else orn['emb'])
        tot = w + orn['kvtok']*ctx/MiB + orn['state'] + ws9(ctx)
        ram=RAM_MAP-128; mtt=ram-R(128)
        print(f"Ornith Q4_K_M ctx {ctx} embres {er}: weights {w:.1f} total {tot:.1f} margin A128 {mtt-O-tot:.1f}; fits c=4096 VRAM? {tot+kvram(tot)<=4096}")
print("=== Garlic control")
core=4119.449; trimmed = core-96.5
print("core",core,"kv_hi trimmed",trimmed,"kern",kvram(trimmed),"slack c=4096",4096-kvram(trimmed)-trimmed)
fp16 = 3880.148+512+50.25+26.55
print("garlic fp16kv 16K", fp16, "slack c=4096", 4096-kvram(fp16)-fp16)
