#!/usr/bin/env python3
"""Pinned Bonaire offline compiler and ABI/audit manifest exporter.

GPL-3.0-or-later; descriptor/PKRN conventions from Garlic e8263d9.
Run on strix-coordinator. This program does not open any GPU device.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from pkrn import Bundle, Elf, audit_assembly, sha256

CLANG = '/nix/store/546z2n8r63az6sbi68gddc9pz62p7mxa-clang-21.1.8/bin/clang'
FLAGS = ['-x', 'cl', '-cl-std=CL1.2', '-cl-no-stdinc', '-target',
         'amdgcn-amd-amdhsa', '-mcpu=bonaire', '-nogpulib', '-O3', '-ffast-math',
         '-Xclang', '-target-feature', '-Xclang', '-flat-for-global',
         '-Xclang', '-target-feature', '-Xclang', '-enable-ds128']


def interface_for(name):
    if name in {
        'loyal_index_score', 'loyal_attn_part', 'loyal_attn_merge',
        'loyal_conv_probe', 'loyal_conv_commit', 'loyal_delta_probe',
        'loyal_hc_norm', 'loyal_hc_silu', 'loyal_hc_blend', 'loyal_residual',
        'loyal_shared_mul', 'loyal_mlp_add', 'loyal_conv', 'loyal_delta_params',
        'loyal_delta_step', 'loyal_delta_out', 'loyal_prepare_qkv', 'loyal_attention_score',
        'loyal_attention_mix', 'loyal_ple_row', 'loyal_ple_gate', 'loyal_ple_add',
    }:
        return 'graph.decode/loyal-v2/' + name.removeprefix('loyal_')
    if name == "loyal_u8_pair":
        return "linear.pair/loyal-v2/f32.u8-f16-bf16.2048"
    if name == "loyal_u8_mv":
        return "linear.decode/loyal-v2/f32.u8-f16-bf16"
    if name == "loyal_bf16_mv":
        return "linear.decode/loyal-v2/f32.bf16"
    if name == "loyal_embed":
        return "embedding.gather/loyal-v2/f32.u8-f16-bf16"
    if name == "loyal_router":
        return "moe.router/loyal-v2/f32.top8"
    if name == "loyal_q3k_head":
        return "linear.output/q3_k/f32.loyal-6gb"
    if name == "loyal_tq1_mv":
        return "linear.decode/tq1_0/f32.loyal-6gb"
    if name == "loyal_h1024":
        return "transform.fwht/loyal-6gb/f32.signed-after-1024"
    if name == "loyal_silu_fwht":
        return "activation.silu-mul-fwht/loyal-v2/f32.signed-after-512"
    if name == "loyal_silu_up":
        return "activation.silu-mul/loyal-v2/f32.gate-up"
    if name == "loyal_mix":
        return "moe.reduce/loyal-v2/f32.top8"
    if name == "loyal_gate_up":
        return "linear.gate-up/loyal-v2/f32.direct"
    if name == "loyal_down":
        return "linear.down/loyal-v2/f32.direct"
    if name == "loyal_fwht":
        return "transform.fwht/loyal-v2/f32.signed-after-512"
    if name == 'ptq_embedding':
        return 'embedding.gather/ptq1_0/f32.source-row-v1'
    if name=='conv_silu_prism':
        return 'conv.causal/f32/f32.silu4'
    if name=='delta_step_prism':
        return 'state.delta/f32/f32.prism-l2'
    if name=='norm_f32':
        return 'norm.rms/f32/f32.prism'
    if name=='sum128_f32':
        return 'activation.sum128/f32/f32.prism'
    if name=='silu_mul_f32':
        return 'activation.silu-mul/f32/f32.prism'
    if name=='residual_f32':
        return 'residual.add/f32/f32.prism'
    if name=='qk_rope_f16':
        return 'attn.prepare/qk-f32-kv-f16/f32.qwen35-neox64'
    if name=='sigmoid_gate_f32':
        return 'activation.sigmoid-gate/f32/f32.prism'
    if name in ('q4k_mv','q6k_mv'):
        return 'linear.decode/'+('q4_k' if name=='q4k_mv' else 'q6_k')+'/f32.direct'
    if name in ('attn_part_f16_r4','attn_part_f16_r6'):
        return 'attn.decode/kv-f16/f32.ratio'+name[-1]
    if name=='attn_merge_f16':
        return 'attn.merge/kv-f16/f32.prism'
    if name.startswith(('fwht_','ifwht_')):
        block=name.rsplit('_',1)[1]
        return f'transform.{"ifwht" if name.startswith("ifwht") else "fwht"}/signed-b{block}/f32.prism'
    if name == 'f32_gate':
        return 'linear.gates/f32/f32.prism-unrotated'
    if name == 'checksum_u32':
        return 'memory.checksum/u32/u32.mix-sum32-xor32-v1'
    if name == 'xor_u32':
        return 'memory.coherence/u32/u32.index-salted-xor-v1'
    if name == 'clock_chain':
        return 'device.clocks/none/f32.dependent-add64'
    if name in ('ta_mv','ta2_mv','tb_mv'):
        return 'linear.decode/ptq1_0/f32.'+{'ta_mv':'arithmetic','ta2_mv':'telescoped','tb_mv':'lut'}[name]
    if name == 'add':
        return 'elementwise.add/f32/f32.garlic'
    if name == 'copy_f32':
        return 'memory.copy/f32/f32.garlic'
    if name == 'rmsnorm':
        return 'norm.rms/f32/f32.garlic'
    if name.startswith('swar3_'):
        return 'linear.decode/q3s/i8.garlic'
    if name.startswith('swar_'):
        return 'linear.decode/q4s/i8.garlic'
    # The exact upstream symbol defines the remaining mixed numerical
    # contracts. These are deliberately not advertised as generic f32 ops.
    return f'control.{name}/garlic-native/garlic-native.v1'


def assembly_metadata(assembly, *, reject_spills=True):
    if '\t.amdgpu_metadata' not in assembly:
        raise ValueError('assembly has no AMDGPU metadata')
    out = {}
    for item in assembly.split('\t.amdgpu_metadata', 1)[1].split('  - .args:')[1:]:
        name = re.search(r'^    \.name:\s+([A-Za-z0-9_]+)\s*$', item, re.M)
        if not name:
            raise ValueError('metadata kernel has no name')
        name = name.group(1)
        def scalar(key):
            m = re.search(r'^    \.' + key + r':\s+(\d+)\s*$', item, re.M)
            if not m:
                raise ValueError(f'{name}: metadata missing {key}')
            return int(m.group(1))
        if reject_spills and (scalar('private_segment_fixed_size') or scalar('sgpr_spill_count') or scalar('vgpr_spill_count')):
            raise ValueError(f'{name}: scratch/spills unsupported')
        if scalar('wavefront_size') != 64:
            raise ValueError(f'{name}: wave64 required')
        dims = re.search(r'^    \.reqd_workgroup_size:\s*\n\s+- (\d+)\s*\n\s+- (\d+)\s*\n\s+- (\d+)', item, re.M)
        if not dims:
            raise ValueError(f'{name}: explicit required local dimensions required')
        args = []
        for arg in re.split(r'^      - ', item.split('    .group_segment_fixed_size:', 1)[0], flags=re.M)[1:]:
            fields = dict(re.findall(r'\.([a-z_]+):\s+([^\n]+)', arg))
            if fields.get('value_kind', '').strip() not in ('global_buffer', 'by_value'):
                raise ValueError(f'{name}: hidden/local/unsupported argument')
            offset, size = int(fields['offset']), int(fields['size'])
            kind = fields['value_kind'].strip()
            if kind == 'global_buffer' and (size != 8 or offset % 8):
                raise ValueError(f'{name}: GPU pointer argument ABI differs')
            if kind == 'by_value' and (size not in (4, 8) or offset % min(size, 8)):
                raise ValueError(f'{name}: scalar argument ABI differs')
            args.append(dict(offset=offset, size=size, value_kind=kind,
                             type_name=fields.get('type_name', '').strip().strip("'"),
                             address_space=fields.get('address_space', '').strip() or None))
        out[name] = dict(kernarg_schema=args, local_dims=[int(x) for x in dims.groups()],
                         wavefront_size=64, sgpr_count=scalar('sgpr_count'),
                         vgpr_count=scalar('vgpr_count'))
    return out


def rebuild_report(elf, assembly, original=None):
    """Describe a rejected build without exporting it as a usable bundle."""
    text_index = elf.section_names.index('.text')
    text = elf.section_data(text_index)
    records = []
    for symbol, (sec, offset, size, _) in sorted(elf.symbols.items()):
        if symbol.endswith('.kd'):
            import struct
            kd = elf.section_data(sec)[offset:offset+64]
            lds, scratch, kernarg = struct.unpack_from('<III', kd)
            rsrc1, rsrc2, props = struct.unpack_from('<IIH', kd, 48)
            name = symbol[:-3]
            records.append(dict(name=name, entry_offset=elf.symbols[name][1],
                                text_bytes=elf.symbols[name][2], scratch_bytes=scratch,
                                declared_lds_bytes=lds, kernarg_size=kernarg,
                                rsrc1=rsrc1, rsrc2=rsrc2 | (((lds+511)//512) << 15),
                                descriptor_properties=props))
    report = dict(schema_version=1, status='rejected' if any(r['scratch_bytes'] for r in records) else 'audited',
                  kernel_count=len(records), text_bytes=len(text), text_sha256=sha256(text),
                  scratch_kernels=[r for r in records if r['scratch_bytes']],
                  assembly_audit=audit_assembly(assembly), kernels=records)
    if original:
        old = {k.name:k for k in original.kernels}
        spans = sorted(original.kernels, key=lambda k:k.entry)
        lengths = {k.name:(spans[i+1].entry if i+1 < len(spans) else len(original.text))-k.entry
                   for i,k in enumerate(spans)}
        common = [r for r in records if r['name'] in old]
        report['control_comparison'] = dict(
            same_resource_count=sum((old[r['name']].rsrc1, old[r['name']].rsrc2) == (r['rsrc1'], r['rsrc2']) for r in common),
            same_instruction_prefix_count=sum(original.text[old[r['name']].entry:old[r['name']].entry+r['text_bytes']] == text[r['entry_offset']:r['entry_offset']+r['text_bytes']] for r in common),
            note='Prefix uses ELF symbol size, excludes padding. Canonical binary is retained unchanged.')
    return report


def costs(assembly):
    """Static counts, not dynamic instruction counts or performance claims."""
    out, current = {}, None
    for line in assembly.splitlines():
        m = re.match(r'^([A-Za-z0-9_]+):\s+; @', line)
        if m:
            current = m.group(1)
            out[current] = {}
        if current is None:
            continue
        instruction = line.strip().split(';', 1)[0].split()
        if instruction:
            op = instruction[0]
            cls = ('VALU' if op.startswith('v_') else 'LDS' if op.startswith('ds_')
                   else 'VMEM' if op.startswith('buffer_') else 'SMEM' if op.startswith(('s_load', 's_buffer_load'))
                   else 'SALU' if op.startswith('s_') else None)
            if cls:
                out[current][cls] = out[current].get(cls, 0) + 1
        if line.startswith('.Lfunc_end'):
            current = None
    return dict(kind='static-whole-function-counts', note='Not weighted by loop trip counts.', kernels=out)


def compile_bundle(source, output, *, clang=CLANG, control=None):
    source = source.resolve()
    output.mkdir(parents=True, exist_ok=True)
    version = subprocess.run([clang, '--version'], check=True, capture_output=True, text=True).stdout
    if not re.match(r'clang version 21\.1\.8(?:\s|$)', version):
        raise ValueError('compiler must be pinned clang 21.1.8')
    compiler_hash = sha256(Path(clang).read_bytes())
    # Clang's native saved-temp path emits the assembly used to make this
    # object in one pipeline. Separate -S and -c invocations cannot provide
    # that binding, even when their kernel names happen to match.
    command = [clang, *FLAGS, '-save-temps=obj', '-c', str(source),
               '-o', str((output / 'kernels.o').resolve())]
    commands = [command]
    result = subprocess.run(command, capture_output=True, text=True)
    for filename in ('kernels.s.log', 'kernels.o.log'):
        (output / filename).write_text(result.stdout + result.stderr)
    if result.returncode:
        raise ValueError('compiler failed; inspect kernels.o.log')
    # With -save-temps=obj LLVM 21.1.8 uses the source stem for its saved
    # intermediates, not the object stem. Keep the existing package filenames.
    saved_assembly = output / (source.stem + '.s')
    if not saved_assembly.is_file():
        raise ValueError('compiler omitted the assembly from its object pipeline')
    if saved_assembly != output / 'kernels.s':
        saved_assembly.replace(output / 'kernels.s')
    assembly = (output / 'kernels.s').read_text()
    audit = audit_assembly(assembly)
    elf = Elf((output / 'kernels.o').read_bytes())
    original = Bundle.parse(control.read_bytes()) if control else None
    report = rebuild_report(elf, assembly, original)
    (output / 'rebuild-report.json').write_text(json.dumps(report, indent=2) + '\n')
    bundle, descriptors = elf.export()
    metadata = assembly_metadata(assembly)
    if set(metadata) != {k.name for k in bundle.kernels}:
        raise ValueError('assembly metadata and ELF kernels disagree')
    for name, values in metadata.items():
        descriptors[name].update(values)
        descriptors[name]['interface'] = interface_for(name)
        descriptors[name]['status'] = 'builds'
    (output / 'kernels.bin').write_bytes(bundle.encode())
    compiler = dict(version=version.splitlines()[0], executable=clang,
                    executable_sha256=compiler_hash, target='bonaire', commands=commands,
                    assembly_object_same_pipeline=True)
    manifest = bundle.manifest(compiler=compiler, status='builds', descriptors=descriptors)
    manifest['audit'] = audit
    manifest['source_sha256'] = sha256(source.read_bytes())
    manifest['source_tree'] = {p.name: sha256(p.read_bytes()) for p in sorted(source.parent.iterdir())
                               if p.suffix in ('.cl', '.h')}
    if control:
        original = Bundle.parse(control.read_bytes())
        a, b = {k.name: k for k in original.kernels}, {k.name: k for k in bundle.kernels}
        oa, ob = sorted(a.values(), key=lambda k: k.entry), sorted(b.values(), key=lambda k: k.entry)
        def sizes(records, text):
            return {k.name: (records[i+1].entry if i+1 < len(records) else len(text)) - k.entry
                    for i, k in enumerate(records)}
        sa, sb = sizes(oa, original.text), sizes(ob, bundle.text)
        common = sorted(set(a) & set(b))
        manifest['control_comparison'] = dict(
            control_sha256=sha256(original.encode()),
            common_kernel_count=len(common),
            same_entry_span_count=sum(sa[n] == sb[n] for n in common),
            same_resource_count=sum((a[n].rsrc1, a[n].rsrc2) == (b[n].rsrc1, b[n].rsrc2) for n in common),
            bundle_identical=original.encode() == bundle.encode(),
            note='Span includes inter-entry alignment. Rebuild is diagnostic; unchanged control remains canonical.')
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (output / 'cost.json').write_text(json.dumps(costs(assembly), indent=2) + '\n')
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--clang', default=CLANG)
    p.add_argument('--control', type=Path)
    a = p.parse_args()
    try:
        m = compile_bundle(a.source, a.out, clang=a.clang, control=a.control)
        print(json.dumps({k: m[k] for k in ('kernel_count', 'text_bytes', 'bundle_sha256', 'audit')}))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        p.exit(20, f'compile_bundle: {exc}\n')


if __name__ == '__main__':
    main()
