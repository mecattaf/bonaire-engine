#!/usr/bin/env python3
"""CPU vocabulary lookup review for every ID; this is not encode coverage."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parent
LAB = Path('/tmp/bonaire-tokenizer-dec04')
BUILD = Path('/tmp/bonaire-tokenizer-build-dec04')
ASSETS = LAB/'actual-assets-v3'
NATIVE = LAB/'native-fixture'
ORIGINAL = Path('/tmp/bonaire-models/Ternary-Bonsai-2-2B-PTQ1_0.gguf')


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stream_sha(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as file:
        while raw := file.read(8<<20): result.update(raw)
    return result.hexdigest()


def vocabulary(raw):
    position = 0
    def read(fmt):
        nonlocal position
        fmt = '<'+fmt
        size = struct.calcsize(fmt)
        values = struct.unpack_from(fmt,raw,position)
        position += size
        return values[0] if len(values)==1 else values
    def string():
        nonlocal position
        size = read('Q')
        value = raw[position:position+size].decode()
        position += size
        return value
    formats = {0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}
    def value(typ,keep):
        if typ == 8: return string()
        if typ == 9:
            kind,count = read('I'),read('Q')
            assert kind != 9 and count < 1<<24
            data = [value(kind,True) for _ in range(count)]
            return data if keep else None
        return read(formats[typ])
    assert read('4s') == b'GGUF' and read('I') == 3
    assert read('Q') == 0
    count = read('Q')
    result = {}
    wanted = {'tokenizer.ggml.tokens','tokenizer.ggml.token_type','tokenizer.ggml.eos_token_id'}
    for _ in range(count):
        name,typ = string(),read('I')
        item = value(typ,name in wanted)
        if name in wanted: result[name] = item
    return result


def main():
    assert sha(NATIVE) == '99c43bfeacb51294be2607ffe9d2e3cedef2072df159dc7fb7b7446a08727dc8'
    assert sha(ASSETS/'tokenizer.gguf') == '9a23afdee6c3df28b4209f00471caa7420c542d7dbd87f1e0e93dbe27cfbb213'
    original_sha = stream_sha(ORIGINAL)
    assert original_sha == '36061ad406df8a4903a6db005be350c50fabfaf717f9ef0acf4b76adcd9929fa'
    build = json.loads((LAB/'native-build.json').read_text())
    dependencies = {}
    for name,evidence in build['files'].items():
        path = NATIVE if name=='native-fixture' else BUILD/'bin'/name
        assert path.stat().st_size == evidence['bytes'] and sha(path)==evidence['sha256']
        dependencies[str(path)] = sha(path)
    metadata = vocabulary((ASSETS/'tokenizer.gguf').read_bytes())
    tokens,types = metadata['tokenizer.ggml.tokens'],metadata['tokenizer.ggml.token_type']
    assert len(tokens)==len(types)==248320
    # Independent GPT-2 byte alphabet inversion. No tokenizer library or
    # native token-to-piece implementation supplies these expected bytes.
    visible = list(range(33,127))+list(range(161,173))+list(range(174,256))
    codes,n = list(visible),0
    for byte in range(256):
        if byte not in visible:
            visible.append(byte)
            codes.append(256+n)
            n += 1
    inverse = {chr(code):byte for byte,code in zip(visible,codes)}
    attr = {1:4,2:1,3:8,4:16,5:2,6:32}
    environment = {k:v for k,v in os.environ.items() if not k.startswith('LLAMA_ARG_')
                   and k not in ('LD_PRELOAD','LD_AUDIT','HF_TOKEN')}
    environment['LD_LIBRARY_PATH'] = str(BUILD/'bin')
    reports = []
    eog = None
    for batch,(begin,end) in enumerate(((0,124160),(124160,248320))):
        cases = {'token_cases':[],'chat_cases':[],'selected_ids':list(range(begin,end))}
        case_path = ROOT/f'lookup-batch-{batch}.json'
        case_raw = json.dumps(cases,separators=(',',':')).encode()
        assert len(case_raw) <= 1<<20
        case_path.write_bytes(case_raw)
        outputs = []
        for label,model in [('original',ORIGINAL),('component',ASSETS/'tokenizer.gguf')]:
            output = ROOT/f'lookup-{batch}-{label}.json'
            assert not output.exists()
            command = [str(NATIVE),str(model),str(case_path),str(ASSETS/'chat_template.jinja'),str(output)]
            done = subprocess.run(command,env=environment,capture_output=True,timeout=120)
            (ROOT/f'lookup-{batch}-{label}.stderr.log').write_bytes(done.stderr)
            assert done.returncode == 0, done.stderr[-1000:]
            got = json.loads(output.read_text())
            assert got['vocab_only'] is True and got['load_mode']=='none'
            assert got['context_created'] is False and got['contains_model_execution'] is False
            assert got['cpu_backend_devices']==['CPU'] and got['source_file_mapping_present'] is False
            assert got['vocabulary_size']==248320 and len(got['selected_ids'])==end-begin
            if eog is None: eog = got['eog_ids']
            assert got['eog_ids']==eog
            outputs.append(got)
        assert outputs[0]==outputs[1]
        for i,row in enumerate(outputs[0]['selected_ids'],begin):
            assert row['id']==i and row['text']==tokens[i]
            assert row['attributes']==attr[types[i]], (i,types[i],row['attributes'])
            if types[i] == 1:
                expected = bytes(inverse[c] for c in tokens[i])
            elif types[i] in (3,4):
                expected = tokens[i].encode()
            elif types[i] == 5:
                expected = b''
            else:
                raise AssertionError(('unreviewed token type',i,types[i]))
            assert row['piece_bytes_hex']==expected.hex(), i
            assert row['eog']==(i in eog)
        reports.append({'id_first':begin,'id_last':end-1,'rows':end-begin,
                        'source_component_native_results_equal':True,
                        'metadata_text_type_piece_mismatches':0,
                        'cases_sha256':sha(case_path),
                        'original_output_sha256':sha(ROOT/f'lookup-{batch}-original.json'),
                        'component_output_sha256':sha(ROOT/f'lookup-{batch}-component.json')})
        print(json.dumps({'batch':batch,'rows':end-begin,'status':'pass'}),flush=True)
    assert metadata['tokenizer.ggml.eos_token_id'] in eog
    assert dependencies == {name:sha(name) for name in dependencies}
    result = {'schema_version':1,'status':'pass','evidence_location':'lab-cpu-native-vocabulary-only',
              'contains_gpu_execution':False,'contains_model_execution':False,'console_qualified':False,
              'coverage':'All248320 ID text/type/EOG/piece lookups; no text encoding or chat fixtures in this protocol',
              'unused_rows':types.count(5),'unused_piece_bytes':'empty, matching native unsupported-type suppression',
              'does_not_establish_unused_row_text_encoding':True,
              'token_type_counts':dict(Counter(types)),'eog_ids':eog,'cases':reports,
              'original_source_sha256':original_sha,'native_dependency_sha256':dependencies,
              'source_hashes':{str(p):sha(p) for p in
                [Path(__file__),NATIVE,LAB/'native-build.json',ASSETS/'tokenizer.gguf',ASSETS/'chat_template.jinja']},
              'source_file_mapping_absent_for_all_native_runs':True}
    (ROOT/'all-rows-review.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__': main()
