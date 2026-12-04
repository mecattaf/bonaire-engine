"""Reproduce direct byte audits and LLVM-encoded negative controls on CPU."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--source', type=Path, required=True)
p.add_argument('--clrx-prefix', type=Path, required=True)
p.add_argument('--clang', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
a.source = a.source.resolve()
a.out.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(a.source / 'tools/compile'))
from pkrn import Elf, Bundle, Kernel

sha = lambda data: hashlib.sha256(data).hexdigest()
fixture = Path(__file__).with_name('forbidden.s')
command = [str(a.clang), '-target', 'amdgcn-amd-amdhsa', '-mcpu=gfx704',
           '-x', 'assembler', '-c', str(fixture), '-o', str(a.out / 'forbidden.o')]
result = subprocess.run(command, capture_output=True, text=True, check=True)
(a.out / 'llvm.stderr').write_text(result.stderr)
obj = Elf((a.out / 'forbidden.o').read_bytes())
raw = obj.section_data(obj.section_names.index('.text'))
for name, data in [('forbidden', raw), ('unknown', bytes.fromhex('ffffffff'))]:
    (a.out / (name + '.pkrn')).write_bytes(Bundle((Kernel('fixture', 0, 0, 12, 6, 4),), data).encode())

results = []
def run(path, name, expected):
    command = [sys.executable, str(a.source / 'tools/compile/audit_bundle.py'), str(path),
               '--disassembler', str(a.clrx_prefix / 'bin/clrxdisasm'),
               '--assembler', str(a.clrx_prefix / 'bin/clrxasm'), '--out', str(a.out / name)]
    completed = subprocess.run(command, capture_output=True, text=True)
    record = json.loads((a.out / name / 'receipt.json').read_text())
    if record['status'] != expected or completed.returncode != (0 if expected == 'pass' else 1):
        raise ValueError(f'{name} unexpected audit result: {record}')
    results.append({'name': name, 'status': record['status'],
                    'bundle_sha256': record['bundle_sha256'],
                    'receipt_sha256': sha((a.out / name / 'receipt.json').read_bytes()),
                    'instruction_count': record.get('instruction_count'),
                    'covered_bytes': record.get('covered_bytes')})
    print(json.dumps(results[-1]), flush=True)
    return record

bundles = sorted((a.source / 'kernels').rglob('kernels.bin'))
if len(bundles) != 11:
    raise ValueError('This frozen protocol expects exactly11 recorded bundles')
for bundle in bundles:
    name = bundle.parent.relative_to(a.source / 'kernels').as_posix().replace('/', '__')
    run(bundle, name, 'pass')
bad = run(a.out / 'forbidden.pkrn', 'negative-forbidden', 'fail')
expected = {'ds_read_b96', 'ds_write_b96', 'ds_read_b128', 'ds_write_b128',
            'flat_load_dword', 'flat_store_dword'}
if ({i['mnemonic'] for i in bad['forbidden_instructions']} != expected
        or len(bad['forbidden_instructions']) != 6 or not bad['roundtrip_byte_exact']):
    raise ValueError('LLVM-encoded negative fixture did not detect all six forbidden instructions')
unknown = run(a.out / 'unknown.pkrn', 'negative-unknown', 'fail')
if 'unknown instruction' not in unknown.get('error', ''):
    raise ValueError('Unknown instruction fixture was not explicitly rejected')
summary = {'format': 'BONAIRE-DIRECT-ISA-PROTOCOL-1', 'status': 'pass',
           'protocol_sha256': sha(Path(__file__).read_bytes()),
           'negative_source_sha256': sha(fixture.read_bytes()),
           'llvm_assembler': {'command': command, 'binary_sha256': sha(a.clang.read_bytes()),
                              'version': subprocess.check_output([str(a.clang), '--version'], text=True)},
           'bundle_count': len(bundles), 'results': results,
           'contains_gpu_execution': False, 'console_qualified': False}
(a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
