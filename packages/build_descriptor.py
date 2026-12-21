#!/usr/bin/env python3
"""Derive qwen35 family descriptors from measured pinned GGUF inventories."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engines.qwen35.conventions import V_ORDER_ROLES,validate_conventions


def descriptor(inventory,package):
    m=inventory['metadata']
    if m.get('prism.hadamard.sign_mode') == 'explicit-post':
        raise ValueError('explicit-post requires a separate projection contract')
    if m['general.architecture']!='qwen35':raise ValueError('unsupported model family')
    nmtp=m.get('qwen35.nextn_predict_layers',0)
    n=m['qwen35.block_count']-nmtp
    interval=m['qwen35.full_attention_interval']
    if n not in (32,64) or nmtp not in (0,1) or interval!=4:
        raise ValueError('unqualified qwen35 trunk schedule')
    layers=['attention' if (i+1)%interval==0 else 'deltanet' for i in range(n)]
    q=m['qwen35.attention.head_count'];kv=m['qwen35.attention.head_count_kv']
    if q%kv:raise ValueError('fractional GQA ratio')
    block=m.get('prism.hadamard.block_size')
    if block not in (None,1024,4096):raise ValueError('unknown Hadamard block size')
    conventions=dict(norm_weights='already_1_plus_w',ssm_a='already_negative_exp',
                     source_v_order='tiled',runtime_v_order='grouped',v_order_import_count=1,
                     v_order_roles=list(V_ORDER_ROLES),q_gate_order='interleaved_per_query_head',
                     l2_norm='one_over_max_sqrt_eps',
                     alpha_beta_input='unsigned_unrotated_norm',
                     sign_placement='fwht_prologue' if block else 'none',
                     embedding_transform='D(Hx)' if block else 'none',
                     projection_transform='H(Dx)' if block else 'none',
                     hadamard_gdn_v_grouped_metadata=m.get('prism.hadamard.gdn_v_grouped'))
    validate_conventions(conventions)
    head=[t for t in inventory['tensors'] if t['name']=='output.weight']
    if len(head)!=1:raise ValueError('complete untied output head required')
    gate_codecs=sorted({t['codec'] for t in inventory['tensors'] if
                       t['name'].endswith(('ssm_alpha.weight','ssm_beta.weight'))})
    return dict(schema_version=1,package=package,family='qwen35',status='harvested',
                evidence_location='lab-cpu-header',source=inventory['source'],
                source_header_sha256=inventory['header_sha256'],
                context_floor=16384,context_ceiling=24576,kv_dtype='f16',state_dtype='f32',
                activation_dtype='f32',trunk_layers=n,mtp_layers=nmtp,mtp_enabled=False,
                alpha_beta_weight_codecs=gate_codecs,
                layer_types=layers,full_attention_mask=f'0x{sum(1<<i for i,x in enumerate(layers) if x=="attention"):016x}',
                hidden_size=m['qwen35.embedding_length'],intermediate_size=m['qwen35.feed_forward_length'],
                query_heads=q,kv_heads=kv,gqa_ratio=q//kv,head_dim=m['qwen35.attention.key_length'],
                linear_key_heads=m['qwen35.ssm.group_count'],linear_value_heads=m['qwen35.ssm.time_step_rank'],
                linear_key_dim=m['qwen35.ssm.state_size'],
                linear_value_dim=m['qwen35.ssm.inner_size']//m['qwen35.ssm.time_step_rank'],
                conv_kernel=m['qwen35.ssm.conv_kernel'],rope_dims=m['qwen35.rope.dimension_count'],
                rope_theta=m['qwen35.rope.freq_base'],rms_epsilon=m['qwen35.attention.layer_norm_rms_epsilon'],
                head_rows=head[0]['dims'][1],hadamard_block=block,conventions=conventions,
                gates=dict(R0='header-and-published-identity',R1='pending',R3='pending',R4='pending',R5='pending'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inventory',type=Path)
    p.add_argument('--package',required=True)
    p.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    out=descriptor(json.loads(a.inventory.read_text()),a.package)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(dict(package=a.package,trunk_layers=out['trunk_layers'],mtp_layers=out['mtp_layers'],gqa_ratio=out['gqa_ratio'])))


if __name__=='__main__':main()
