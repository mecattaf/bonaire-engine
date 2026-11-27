#!/usr/bin/env python3
"""Static qwen35 package assembly with explicit numerical and capacity gates.

No runtime dispatch registry: one provider per exact numeric interface is bound
at build time. Missing graph/convention/provider proofs produce a blocked plan
before any output package is created. Weight bytes are never requantized.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import socket
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'tools/compile'))
from pkrn import Bundle,Kernel,verify_manifest,sha256
from engines.qwen35.conventions import tiled_to_grouped_indices,validate_conventions
from references.ptq_codec import repack_numpy,unpack_numpy

MIB=1<<20
LADDER=['harvested','builds','parity','benched','verified']
OPS={'embedding','norm','linear','alpha_beta','convolution','deltanet','rope_cache',
     'attention','attention_merge','residual','activation','sampler'}


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()


def digest_file(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(8<<20):h.update(chunk)
    return h.hexdigest()


def within(root,path):
    relative=Path(path)
    if relative.is_absolute() or '..' in relative.parts:raise ValueError('package input path must be relative')
    resolved=(root/relative).resolve()
    if not resolved.is_relative_to(root.resolve()):raise ValueError('input path escapes source root')
    return resolved


def read_json(root,path):return json.loads(within(root,path).read_text())


def trunk_tensors(inventory,descriptor):
    n=descriptor['trunk_layers']
    return [t for t in inventory['tensors']
            if not (re.match(r'^blk\.(\d+)\.',t['name']) and int(t['name'].split('.')[1])>=n)]


def tensor_action(tensor,descriptor):
    """Lossless row-only import; folded ssm_out columns already grouped."""
    name=tensor['name']
    stem=name.split('.',2)[2] if name.startswith('blk.') else name
    nk,nv=descriptor['linear_key_heads'],descriptor['linear_value_heads']
    hd,hk=descriptor['linear_value_dim'],descriptor['linear_key_dim']
    if stem=='ssm_out.weight' and descriptor['hadamard_block']:
        if descriptor['conventions']['hadamard_gdn_v_grouped_metadata'] is not True:
            raise ValueError('ungrouped folded ssm_out import is not implemented')
        return dict(kind='already_grouped_folded_columns',permutation=None)
    if stem=='ssm_out.weight' and not descriptor['hadamard_block']:
        return dict(kind='unimplemented_unfolded_grouped_column_import',permutation=None)
    if nk==nv:return dict(kind='identity',permutation=None)
    if stem in ('attn_qkv.weight','ssm_conv1d.weight'):
        prefix=2*nk*hk
        p=list(range(prefix))+[prefix+i for i in tiled_to_grouped_indices(nk,nv,hd)]
    elif stem=='attn_gate.weight':p=tiled_to_grouped_indices(nk,nv,hd)
    elif stem in ('ssm_alpha.weight','ssm_beta.weight','ssm_a','ssm_dt.bias'):
        p=tiled_to_grouped_indices(nk,nv)
    else:return dict(kind='identity',permutation=None)
    rows=tensor['dims'][-1]
    if len(p)!=rows or sorted(p)!=list(range(rows)):
        raise ValueError(f'{name}: invalid head-row import permutation')
    return dict(kind='tiled_to_grouped_once',permutation=p)


def ledger(inventory,descriptor,recipe,memtotal,os_budget,pages_limit):
    context=recipe.get('context_cap',16384)
    if not 16384<=context<=24576:raise ValueError('single-console context must be in [16384,24576]')
    if recipe.get('mtp',False):raise ValueError('MTP requires a separate qualified recipe')
    tensors=trunk_tensors(inventory,descriptor)
    weights=sum(t['bytes'] for t in tensors)
    if not recipe.get('embedding_resident',True):
        raise ValueError('streamed embedding needs its own qualified row-cache recipe')
    attention=descriptor['layer_types'].count('attention')
    recurrent=descriptor['layer_types'].count('deltanet')
    kv=attention*descriptor['kv_heads']*descriptor['head_dim']*context*2*2
    state=recurrent*descriptor['linear_value_heads']*descriptor['linear_key_dim']*descriptor['linear_value_dim']*4
    conv=recurrent*(2*descriptor['linear_key_heads']*descriptor['linear_key_dim']+
                    descriptor['linear_value_heads']*descriptor['linear_value_dim'])*(descriptor['conv_kernel']-1)*4
    workspace=recipe['workspace_bytes']
    if workspace<20*MIB:raise ValueError('workspace omits bounded arguments/code/logit reserve')
    # Alignment is included in the physical weight allocation, not hidden in O.
    aligned_weights=sum((t['bytes']+255)//256*256 for t in tensors)
    total=aligned_weights+kv+state+conv+workspace
    budget=memtotal-os_budget
    if memtotal<=0 or os_budget<128*MIB or budget<=0:raise ValueError('invalid physical capacity budget')
    return dict(schema_version=1,configuration='G',context_cap=context,
                weights_payload_bytes=weights,weights_allocation_bytes=aligned_weights,
                kv_bytes=kv,deltanet_state_bytes=state,conv_state_bytes=conv,
                workspace_including_code_args_bytes=workspace,total_gpu_user_bytes=total,
                memtotal_bytes=memtotal,os_budget_bytes=os_budget,pages_limit=pages_limit,
                gtt_limit_bytes=pages_limit*4096,margin_bytes=budget-total,
                fits=total<=budget and total<=pages_limit*4096,
                provisional=True,reason='MemTotal and OS overhead await per-unit A1/A3 evidence',
                estimated_kernel_vram_bytes=17*MIB+math.ceil(total/(1<<30))*2*MIB)


def plan(root,recipe_path,memtotal,os_budget,pages_limit):
    recipe=read_json(root,recipe_path)
    descriptor=read_json(root,recipe['descriptor'])
    inventory=read_json(root,recipe['inventory'])
    validate_conventions(descriptor['conventions'])
    if descriptor['kv_dtype']!='f16' or descriptor['state_dtype']!='f32' or descriptor['activation_dtype']!='f32':
        raise ValueError('published package precision contract changed')
    if descriptor['package']!=recipe['package'] or descriptor['source']!=inventory['source']:
        raise ValueError('recipe/descriptor/source identity disagrees')
    if descriptor['source_header_sha256']!=inventory['header_sha256']:
        raise ValueError('descriptor was derived from a different GGUF header')
    expected_ops=set(OPS)
    if descriptor['hadamard_block']:expected_ops|={'fwht','inverse_fwht','projection_prepare'}
    if set(recipe['operations'])!=expected_ops:raise ValueError('recipe omits or invents a qwen35 graph operation')
    blockers=[]
    if recipe.get('tokenizer_sha256') is None:blockers.append('tokenizer artifact/hash not pinned')
    if descriptor['hadamard_block']:
        m=inventory['metadata'];widths=m['prism.hadamard.sign_widths'];signs=m['prism.hadamard.sign_values']
        if not isinstance(signs,list) or len(signs)!=sum(widths) or any(s not in (-1,1) for s in signs):
            raise ValueError('complete exact Hadamard sign vectors required')
        if (m['prism.hadamard.version']!=1 or m['prism.hadamard.sign_mode']!='explicit'
            or m['prism.hadamard.axis']!='input-last-dimension'
            or m['prism.hadamard.transform']!='normalized-sylvester-walsh-hadamard'):
            raise ValueError('unsupported Hadamard transform convention')
    proofs={}
    for gate,path in recipe['proofs'].items():
        if path is None:
            blockers.append(f'{gate}: proof missing');continue
        proof=read_json(root,path)
        if proof.get('status')!='pass' or proof.get('gate')!=gate:
            blockers.append(f'{gate}: passing named proof required');continue
        proofs[gate]=dict(path=path,sha256=sha256(canonical(proof)))
        if gate=='B0-R1':
            source=inventory['source']
            match=[s for s in proof.get('sources',[]) if s.get('file')==source['file']]
            if len(match)!=1 or match[0].get('sha256')!=source['published_sha256'] or not match[0].get('verified'):
                raise ValueError('R1 proof belongs to another source artifact')
        elif gate=='B0-R2':
            source=inventory['source']
            match=[s for s in proof.get('sources',[]) if s.get('file')==source['file']]
            if (len(match)!=1 or match[0].get('sha256')!=source['published_sha256']
                or not proof.get('cases') or not proof.get('metadata_equal')
                or not all(c.get('pass_gate') and c.get('bit_mismatches')==0 for c in proof['cases'])):
                raise ValueError('R2 proof belongs to another transform/source or lacks exact cases')
        elif proof.get('descriptor_sha256')!=sha256(canonical(descriptor)):
            raise ValueError(f'{gate}: numerical proof belongs to another descriptor')
    if set(recipe['proofs'])!={'B0-R1','B0-R2','B1-conventions','B1-R4','B2-R5'}:
        raise ValueError('required numerical/convention gate set changed')
    conventions=recipe.get('convention_import_proof')
    if conventions is None:blockers.append('convention import receipt missing')
    else:
        proof=read_json(root,conventions)
        if (proof.get('status')!='pass' or proof.get('descriptor_sha256')!=sha256(canonical(descriptor))
            or proof.get('source_header_sha256')!=inventory['header_sha256']
            or proof.get('v_order_import_count')!=1
            or proof.get('folded_out_columns')!='already_grouped'
            or proof.get('alpha_beta_input')!='unsigned_unrotated_norm'):
            raise ValueError('convention receipt is incomplete or belongs to another descriptor')
    selected=[]
    bindings=[]
    for operation,value in recipe['operations'].items():
        if isinstance(value,list):
            if not value:raise ValueError('empty provider list')
            bindings.extend((operation,binding) for binding in value)
        else:bindings.append((operation,value))
    for operation,binding in bindings:
        if binding is None:
            blockers.append(f'{operation}: numeric interface/provider missing');continue
        interface=binding['interface']
        if not all(k in binding for k in ('bundle','manifest','kernel')):
            raise ValueError('static binding must name bundle, manifest and kernel')
        bundle=Bundle.parse(within(root,binding['bundle']).read_bytes())
        manifest=read_json(root,binding['manifest'])
        verify_manifest(bundle,manifest)
        matches=[r for r in manifest['kernels'] if r['name']==binding['kernel']]
        if len(matches)!=1 or matches[0]['interface']!=interface:
            raise ValueError('numeric interface and kernel binding differ')
        rec=matches[0]
        if rec.get('status') not in LADDER or LADDER.index(rec['status'])<LADDER.index('parity'):
            blockers.append(f'{operation}: provider has not passed parity')
        else:
            evidence=rec.get('parity',{})
            if not evidence.get('receipt_path'):
                blockers.append(f'{operation}: parity receipt not bound')
            else:
                receipt=within(root,evidence['receipt_path']).read_bytes()
                record=json.loads(receipt)
                if (sha256(receipt)!=evidence.get('receipt_sha256') or record.get('status')!='pass'
                    or record.get('source_sha256')!=manifest.get('source_sha256')
                    or not any(rec['name'] in c.get('components',[c.get('kernel')]) and c.get('pass_gate') for c in record.get('cases',[]))):
                    raise ValueError('kernel parity receipt/source binding differs')
        selected.append(dict(operation=operation,interface=interface,kernel=binding['kernel'],
                             bundle=binding['bundle'],manifest=binding['manifest'],
                             bundle_sha256=manifest['bundle_sha256'],manifest_sha256=sha256(canonical(manifest))))
    budget=ledger(inventory,descriptor,recipe,memtotal,os_budget,pages_limit)
    if not budget['fits']:blockers.append('ledger exceeds MemTotal-O or declared GTT limit')
    actions=[]
    for tensor in trunk_tensors(inventory,descriptor):
        action=tensor_action(tensor,descriptor)
        if action['kind'].startswith('unimplemented'):
            blockers.append(f'{tensor["name"]}: {action["kind"]}')
        actions.append(dict(name=tensor['name'],action=action['kind'],
                            permutation_sha256=sha256(canonical(action['permutation'])) if action['permutation'] else None))
    return dict(schema_version=1,package=recipe['package'],status='blocked' if blockers else 'ready_to_assemble',
                blockers=blockers,recipe=recipe_path,recipe_sha256=sha256(canonical(recipe)),
                descriptor=recipe['descriptor'],descriptor_sha256=sha256(canonical(descriptor)),
                inventory=recipe['inventory'],inventory_sha256=sha256(canonical(inventory)),
                source=inventory['source'],bindings=selected,proofs=proofs,ledger=budget,
                tensor_actions=actions,qualification='not console-qualified')


def export_tensor(source,tensor,descriptor,destination):
    """Stream one exact tensor with a bounded 64-row PTQ tile staging area."""
    action=tensor_action(tensor,descriptor)
    perm=action['permutation']
    codec=tensor['codec']
    original=hashlib.sha256();imported=hashlib.sha256();packed_digest=hashlib.sha256()
    source.seek(tensor['absolute_offset'])
    remaining=tensor['bytes']
    while remaining:
        raw=source.read(min(8<<20,remaining))
        if not raw:raise ValueError('source tensor truncated')
        original.update(raw);remaining-=len(raw)
    begin=destination.tell()
    if codec=='PTQ1_0':
        columns,rows=tensor['dims']
        if columns%128 or rows%64:raise ValueError('PTQ tensor needs complete blocks/tiles')
        row_bytes=columns//128*28
        for tile in range(0,rows,64):
            indices=range(tile,tile+64) if perm is None else perm[tile:tile+64]
            chunks=[]
            for row in indices:
                source.seek(tensor['absolute_offset']+row*row_bytes)
                chunk=source.read(row_bytes)
                if len(chunk)!=row_bytes:raise ValueError('source PTQ row truncated')
                chunks.append(chunk)
            raw=b''.join(chunks)
            packed=repack_numpy(raw,64,columns)
            if unpack_numpy(packed,64,columns)!=raw:raise ValueError('PTQ repack round-trip differs')
            imported.update(raw);packed_digest.update(packed);destination.write(packed)
        layout='t1p-tile64-block128-word7-lane64'
    elif codec=='F32':
        if perm is None:
            source.seek(tensor['absolute_offset']);remaining=tensor['bytes']
            while remaining:
                raw=source.read(min(8<<20,remaining))
                if not raw:raise ValueError('source F32 tensor truncated')
                imported.update(raw);packed_digest.update(raw);destination.write(raw);remaining-=len(raw)
        else:
            rows=tensor['dims'][-1];row_bytes=tensor['bytes']//rows
            for row in perm:
                source.seek(tensor['absolute_offset']+row*row_bytes);raw=source.read(row_bytes)
                if len(raw)!=row_bytes:raise ValueError('source F32 row truncated')
                imported.update(raw);packed_digest.update(raw);destination.write(raw)
        layout='row-major-f32'
    else:
        raise ValueError(f'{codec}: exact target repack provider not implemented')
    return dict(name=tensor['name'],offset=begin,bytes=destination.tell()-begin,dims=tensor['dims'],codec=codec,
                layout=layout,import_action=action['kind'],source_sha256=original.hexdigest(),
                imported_sha256=imported.hexdigest(),packed_sha256=packed_digest.hexdigest(),
                row_permutation=perm,round_trip='tile-byte-exact; import permutation is bijective')


def combine_kernels(root,bindings):
    bundles={};text=bytearray();kernels=[];records=[];names=set()
    for binding in bindings:
        path=binding['bundle']
        if path not in bundles:
            b=Bundle.parse(within(root,path).read_bytes())
            pad=(-len(text))%256;text.extend(bytes(pad));base=len(text);text.extend(b.text)
            bundles[path]=(b,base,read_json(root,binding['manifest']))
        b,base,m=bundles[path]
        k=next(k for k in b.kernels if k.name==binding['kernel'])
        if k.name in names:
            # A statically shared op may satisfy multiple graph roles.
            if any(r['name']==k.name and r['interface']==binding['interface'] for r in records):continue
            raise ValueError('kernel name collides across providers')
        names.add(k.name)
        new=Kernel(k.name,k.entry+base,k.rsrc1,k.rsrc2,k.user_sgprs,k.kernarg_sgpr)
        kernels.append(new)
        rec=dict(next(r for r in m['kernels'] if r['name']==k.name));rec.update(new.record());records.append(rec)
    bundle=Bundle(tuple(kernels),bytes(text))
    manifest=bundle.manifest(compiler=dict(identity='static assembly',components=[dict(path=p,bundle_sha256=sha256(b.encode()),compiler=m['compiler']) for p,(b,base,m) in bundles.items()]),status='parity')
    manifest['kernels']=records
    verify_manifest(bundle,manifest)
    return bundle,manifest


def assemble(root,plan_path,source_path,tokenizer,output):
    if socket.gethostname()!='strix-coordinator':raise ValueError('weight assembly belongs on Strix')
    if output.resolve().is_relative_to(root.resolve()):raise ValueError('weight outputs must stay outside the source checkout')
    p=json.loads(plan_path.read_text())
    if p['status']!='ready_to_assemble':raise ValueError('package plan remains blocked')
    fresh=plan(root,p['recipe'],p['ledger']['memtotal_bytes'],p['ledger']['os_budget_bytes'],p['ledger']['pages_limit'])
    if canonical(p)!=canonical(fresh):raise ValueError('package inputs changed after planning')
    if digest_file(source_path)!=p['source']['published_sha256']:raise ValueError('source artifact hash mismatch')
    if output.exists():raise ValueError('output package already exists')
    descriptor=read_json(root,p['descriptor']);inventory=read_json(root,p['inventory'])
    recipe=read_json(root,p['recipe'])
    if digest_file(tokenizer)!=recipe['tokenizer_sha256']:raise ValueError('tokenizer differs from recipe pin')
    # Validate every target codec and fold/import before creating output.
    for t in trunk_tensors(inventory,descriptor):
        if t['codec'] not in ('PTQ1_0','F32'):raise ValueError(f'{t["codec"]}: exact repack unavailable')
        if tensor_action(t,descriptor)['kind'].startswith('unimplemented'):
            raise ValueError('tensor convention import is not implemented')
    bundle,manifest=combine_kernels(root,p['bindings'])
    output.mkdir(parents=True)
    index=[]
    with source_path.open('rb') as source,(output/'weights.bin').open('wb') as destination:
        for t in trunk_tensors(inventory,descriptor):
            destination.write(bytes((-destination.tell())%256))
            index.append(export_tensor(source,t,descriptor,destination))
    transforms={k:v for k,v in inventory['metadata'].items() if k.startswith('prism.hadamard.')}
    (output/'model.idx').write_text(json.dumps(dict(schema_version=1,format='BNR-MODEL-IDX-1',descriptor=descriptor,
                                                  transform_metadata=transforms,tensors=index),indent=2)+'\n')
    (output/'kernels.bin').write_bytes(bundle.encode())
    (output/'fixtures').mkdir()
    for rec in manifest['kernels']:
        evidence=rec.get('parity',{})
        if evidence.get('receipt_path'):
            fixture='fixtures/kernel-'+evidence['receipt_sha256']+'.json'
            shutil.copyfile(within(root,evidence['receipt_path']),output/fixture)
            evidence['receipt_path']=fixture
    (output/'kernels.manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (output/'ledger.json').write_text(json.dumps(p['ledger'],indent=2)+'\n')
    shutil.copyfile(tokenizer,output/'tokenizer.json')
    for gate,record in p['proofs'].items():shutil.copyfile(within(root,record['path']),output/'fixtures'/f'{gate}.json')
    hashes={str(f.relative_to(output)):digest_file(f) for f in sorted(output.rglob('*')) if f.is_file()}
    (output/'manifest.json').write_text(json.dumps(dict(schema_version=1,package=p['package'],
        status='assembled',qualification='not console-qualified',source=p['source'],
        recipe_sha256=p['recipe_sha256'],descriptor_sha256=p['descriptor_sha256'],files=hashes,
        bindings={r['interface']:r['kernel'] for r in p['bindings']},ledger_provisional=True),indent=2)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('plan');a.add_argument('recipe');a.add_argument('--memtotal',type=int,required=True)
    a.add_argument('--os-budget',type=int,default=400*MIB);a.add_argument('--pages-limit',type=int,default=1900544)
    a.add_argument('--output',type=Path,required=True)
    a=sub.add_parser('assemble');a.add_argument('plan',type=Path);a.add_argument('--source',type=Path,required=True)
    a.add_argument('--tokenizer',type=Path,required=True);a.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    try:
        if a.command=='plan':
            result=plan(a.root,a.recipe,a.memtotal,a.os_budget,a.pages_limit)
            a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
            print(json.dumps(dict(status=result['status'],blockers=result['blockers'],ledger=result['ledger'])))
            return 30 if result['blockers'] else 0
        assemble(a.root,a.plan,a.source,a.tokenizer,a.output)
        return 0
    except (ValueError,OSError,KeyError,StopIteration) as exc:
        print(f'build_package: {exc}',file=sys.stderr);return 20


if __name__=='__main__':raise SystemExit(main())
