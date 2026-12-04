import hashlib,json,math,shutil,struct,subprocess
from pathlib import Path
repo=Path('/tmp/bonaire-models-dec04');rawrun=Path('/tmp/bonaire-model-golden-v2-dec04');first=Path('/tmp/bonaire-model-golden-dec04');prism=Path('/tmp/bonaire-tokenizer-source-dec04');out=Path('/tmp/bonaire-prism-cpu-2b-baseline-dec04-final')
if out.exists():raise ValueError('baseline output already exists')
out.mkdir()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
name='llamacpp-Ternary-Bonsai-2-2B-PTQ1_0';raw=(rawrun/'output'/f'{name}.bin').read_bytes();earlier=(first/'output'/f'{name}.bin').read_bytes()
if len(raw)!=248320*4:raise ValueError('incomplete vocabulary row')
values=struct.unpack('<248320f',raw)
if not all(math.isfinite(x) for x in values):raise ValueError('nonfinite final logits')
ids=sorted(range(len(values)),key=lambda i:(-values[i],i))[:10]
token_raw=(rawrun/'output'/f'{name}-tokens.bin').read_bytes();tokens=list(struct.unpack('<'+'i'*(len(token_raw)//4),token_raw))
if tokens != [760,7526,11247,303,1004,12570,1785,369]:raise ValueError('native raw-prompt token IDs changed')
run=json.loads((rawrun/'run.json').read_text());build=json.loads(Path('/tmp/bonaire-tokenizer-dec04/native-build.json').read_text());pieces=json.loads((rawrun/'top-token-pieces.json').read_text());piece_by_id={x['id']:bytes.fromhex(x['piece_bytes_hex']).decode('utf-8') for x in pieces['selected_ids']}
for source,target in [(rawrun/'prompt.txt',out/'prompt.txt'),(rawrun/'output'/f'{name}.bin',out/'logits.f32le.bin'),(rawrun/'output'/f'{name}-tokens.bin',out/'input-tokens.i32le.bin'),(rawrun/'run.json',out/'run.json'),(rawrun/'protocol.json',out/'protocol.json'),(rawrun/'stdout.log',out/'stdout.log'),(rawrun/'stderr.log',out/'stderr.log'),(first/'run.json',out/'first-run.json'),(rawrun/'top-token-pieces.json',out/'top-token-pieces.json'),(Path('/tmp/bonaire-tokenizer-dec04/native-build.json'),out/'native-build.json')]:shutil.copy2(source,target)
(out/'protocols').mkdir();shutil.copy2('/tmp/bonaire-model-golden-run-v2-dec04.py',out/'protocols/capture.py');shutil.copy2('/tmp/bonaire-model-golden-finalize-dec04.py',out/'protocols/finalize.py')
for source in ['examples/debug/debug.cpp','ggml/src/ggml-cpu/ggml-cpu.c','src/llama-model.cpp','LICENSE']:
 target=out/'upstream'/source;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(prism/source,target)
logs=(rawrun/'stderr.log').read_text();required=['n_ctx                 = 16384','K (f16):   96.00 MiB, V (f16):   96.00 MiB','R (f32):    1.27 MiB, S (f32):   18.00 MiB']
if not all(x in logs for x in required):raise ValueError('observed context/cache/state policy missing')
dependencies={}
for key,item in build['files'].items():
 if key.startswith('lib'):
  path=Path('/tmp/bonaire-tokenizer-build-dec04/bin')/key
  if sha(path)!=item['sha256']:raise ValueError('native dependency changed')
  dependencies[key]=item
receipt={'schema_version':1,'kind':'native-Prism-CPU-behavior-baseline','status':'captured','source_model':run['source_model'],'source_sha256_before':run['source_model_sha256_before'],'source_sha256_after':run['source_model_sha256_after'],'source_repo':run['source_repo'],'source_revision':run['source_revision'],'source_worktree_clean':not subprocess.check_output(['git','-C',str(prism),'status','--porcelain'],text=True).strip(),'native_source_sha256':run['native_source_sha256'],'native_binary_sha256':run['binary_sha256'],'native_build_receipt_sha256':sha(out/'native-build.json'),'native_dependencies':dependencies,'prompt':(out/'prompt.txt').read_text(),'prompt_utf8_sha256':sha(out/'prompt.txt'),'chat_template_applied':False,'chat_template_sha256':None,'input_token_ids':tokens,'input_positions':list(range(len(tokens))),'committed_prompt_tokens':len(tokens),'decoded_continuation_tokens':0,'pending_greedy_token':{'id':ids[0],'piece':piece_by_id[ids[0]],'logit':values[ids[0]],'committed_to_state':False},'sampling':'offline exact argmax of captured raw row; lowest ID breaks equal-logit ties; no penalty/filter/RNG','top10':[{'id':i,'piece':piece_by_id[i],'logit':values[i]} for i in ids],'logits':{'file':'logits.f32le.bin','dtype':'f32le','shape':[1,248320],'bytes':len(raw),'sha256':sha(out/'logits.f32le.bin'),'all_finite':True,'minimum':min(values),'maximum':max(values)},'repeat':{'first_run_sha256':sha(first/'output'/f'{name}.bin'),'second_run_sha256':sha(out/'logits.f32le.bin'),'fresh_process_rows_byte_identical':raw==earlier,'changed_option':'verbosity only'},'configured_context':16384,'observed_cache_policy':'192MiB KV:K96MiB F16/V96MiB F16; recurrent R1.27MiB F32/S18MiB F32','activation_precision':'PTQ CPU vec_dot_type Q8_0; not an F32 activation oracle','threads':4,'thread_batch':4,'memory_before_kib':run['memory_before_kib'],'maximum_child_rss_kib':run['maximum_child_rss_kib'],'elapsed_seconds':run['elapsed_seconds'],'native_full_model_execution':True,'Bonaire_execution':False,'GPU_execution':False,'PS4_execution':False,'full16K_history_validated':False,'FP32_Bonaire_logit_acceptance_established':False,'readiness_promoted':False,'short_prompt_only':True}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
(out/'README.md').write_text('''# Native Prism CPU 2B behavior baseline

This is a full-model **native Prism CPU behavior capture**, using the original
published Bonsai 2B PTQ GGUF and unmodified pinned debug CLI. It is not Bonaire
execution, an F32 activation oracle, model parity, GPU evidence or PS4 proof.
PTQ CPU dot products use Q8_0 activations. Existing NP64/forced-float numerical
requirements remain required for the intended Bonaire F32 path.

The plain completion prompt is `The largest planet in our solar system is`.
No chat template was applied: the pinned native debug CLI's tokenize call uses
its default parse_special=false. This avoids presenting a chat wrapper as
control token IDs. Eight actual token IDs/positions are retained. The final
complete 248320-row F32 logit vector is finite, and two fresh processes produce
identical bytes. The pending greedy token is recorded; no continuation token
was evaluated or committed.

The run configured 16384-token capacity, four CPU threads, no warmup, no GPU
backend/offload and no weight repacking. Logs observe 192 MiB F16 KV and F32
convolution/recurrent state. A short eight-token prompt does not validate
16K state history, console memory fit or thermal behavior. Runtime and RSS
are preparation-host observations, not console performance measurements.

`receipt.json` binds model hashes before/after, full source/build/dependency
identities, input IDs, precision, complete-logit hash and scope. `protocols/`
contains the exact bounded capture/analysis scripts; `upstream/` preserves
unaltered source files that establish the native logit writer and precision.
The pinned source is PrismML-Eng/llama.cpp43f31f400c66dd44ce52a044119db77c271fed06.
No new inference daemon, GPU route or application runtime was introduced.
''')
files={str(p.relative_to(out)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(out.rglob('*')) if p.is_file()}
(out/'manifest.json').write_text(json.dumps({'schema_version':1,'kind':receipt['kind'],'files':files,'contains_model_weights':False,'PS4_qualified':False,'Bonaire_inference_supported':False},indent=2,sort_keys=True)+'\n')
print(json.dumps({'path':str(out),'total_bytes':sum(p.stat().st_size for p in out.rglob('*') if p.is_file()),'manifest_sha256':sha(out/'manifest.json'),'receipt_sha256':sha(out/'receipt.json'),'logits_sha256':receipt['logits']['sha256'],'greedy':receipt['pending_greedy_token'],'repeat_exact':raw==earlier}))
