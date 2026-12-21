"""Offline compiler pressure check for the two lab probes. Never exports a PKRN."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/compile'))
from compile_bundle import CLANG, FLAGS, assembly_metadata, rebuild_report
from pkrn import Elf, sha256


def probe(source, target):
    command = [CLANG, *FLAGS, str(source)]
    for mode, suffix in (('-S', '.s'), ('-c', '.o')):
        subprocess.run([*command, mode, '-o', str(target.with_suffix(suffix))], check=True)
    assembly = target.with_suffix('.s').read_text()
    binary = Elf(target.with_suffix('.o').read_bytes())
    meta = assembly_metadata(assembly, reject_spills=False)
    report = rebuild_report(binary, assembly)
    return dict(source_sha256=sha256(source.read_bytes()), text_sha256=report['text_sha256'],
                forbidden=report['assembly_audit']['forbidden_instruction_count'],
                kernels={r['name']: dict(vgpr=meta[r['name']]['vgpr_count'],
                                         sgpr=meta[r['name']]['sgpr_count'],
                                         scratch=r['scratch_bytes'], text=r['text_bytes'])
                         for r in report['kernels']})


if __name__ == '__main__':
    files = ('loyal-graph-index/index.cl', 'loyal-graph-index/lab/grouped.cl',
             'loyal-graph/projection.cl', 'loyal-graph/lab/prompt.cl')
    with tempfile.TemporaryDirectory() as tmp:
        result = {f: probe(ROOT / 'kernels' / f, Path(tmp) / Path(f).stem) for f in files}
    with Path(CLANG).open('rb') as binary:
        compiler = hashlib.file_digest(binary, 'sha256').hexdigest()
    print(json.dumps(dict(flags=FLAGS, compiler_sha256=compiler, modules=result,
                          check_sha256=sha256(Path(__file__).read_bytes()),
                          console_qualified=False), indent=2))
