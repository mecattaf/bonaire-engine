import hashlib,json,os,resource,subprocess,sys,time
from pathlib import Path
root=Path('/tmp/bonaire-model-golden-v2-dec04');root.mkdir();binary=Path('/tmp/bonaire-model-golden-dec04/llama-debug');source=Path('/tmp/bonaire-models/Ternary-Bonsai-2-2B-PTQ1_0.gguf');prism=Path('/tmp/bonaire-tokenizer-source-dec04');build=Path('/tmp/bonaire-tokenizer-build-dec04/bin')
mem={line.split(':',1)[0]:int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemTotal:','MemAvailable:'))}
if mem['MemAvailable']<8*1024*1024:raise ValueError('less than8GiB MemAvailable; live services are left alone')
prompt='The largest planet in our solar system is'
(root/'prompt.txt').write_text(prompt)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
command=[str(binary),'-m',str(source),'--load-mode','none','--offline','--save-logits','--logits-output-dir',str(root/'output'),'-c','16384','-b','64','-ub','32','-np','1','-t','4','-tb','4','--poll','0','-ngl','0','-ctk','f16','-ctv','f16','-fa','off','--no-repack','--no-kv-offload','--no-op-offload','--no-warmup','--no-escape','-p',prompt,'--verbose']
metadata={'schema_version':1,'scope':'native pinned Prism CPU behavior capture only; not Bonaire/F32 parity or16K history qualification','command':command,'memory_before_kib':mem,'wall_timeout_seconds':180,'source_repo':'PrismML-Eng/llama.cpp','source_revision':'43f31f400c66dd44ce52a044119db77c271fed06','native_source':'examples/debug/debug.cpp','native_source_sha256':sha(prism/'examples/debug/debug.cpp'),'binary_sha256':sha(binary),'prompt_utf8_sha256':sha(root/'prompt.txt'),'chat_template_applied':False,'chat_template_sha256':None,'reason':'native debug CLI intentionally tokenizes a plain completion prompt; it does not forward parse_special for chat wrappers','context_capacity':16384,'kv_dtype':'f16','recurrent_state_dtype':'f32','activation_precision':'PTQ CPU vec_dot_type Q8_0; not an F32 activation oracle','activation_source':'ggml/src/ggml-cpu/ggml-cpu.c:253','activation_source_sha256':sha(prism/'ggml/src/ggml-cpu/ggml-cpu.c'),'state_source':'src/llama-model.cpp:3254','state_source_sha256':sha(prism/'src/llama-model.cpp'),'gpu_backends':False,'full_model_execution':True,'Bonaire_execution':False,'PS4_execution':False,'decoded_continuation_tokens':0,'sampling':'none; pending greedy token derived from the full raw final logit row afterwards'}
metadata['source_model']={'repo':'prism-ml/Ternary-Bonsai-2-2B-gguf','revision':'a6032a5089ac27e96be3a80c7b42d1ad0bd89887','file':source.name,'published_sha256':'36061ad406df8a4903a6db005be350c50fabfaf717f9ef0acf4b76adcd9929fa','published_file_bytes':429183456}
def stream_sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  while raw:=f.read(8<<20):h.update(raw)
 return h.hexdigest()
metadata['source_model_sha256_before']=stream_sha(source)
if metadata['source_model_sha256_before']!=metadata['source_model']['published_sha256']:raise ValueError('source model SHA mismatch')
metadata['native_build_receipt_sha256']=sha(Path('/tmp/bonaire-tokenizer-dec04/native-build.json'))
metadata['measurement_protocol_sha256']=sha(Path(__file__))
(root/'protocol.json').write_text(json.dumps(metadata,indent=2,sort_keys=True)+'\n')
env={k:v for k,v in os.environ.items() if not k.startswith('LLAMA_ARG_') and k!='HF_TOKEN'};env['LD_LIBRARY_PATH']=str(build);env.pop('LD_PRELOAD',None)
start=time.monotonic();code=1;timeout=False
try:
 result=subprocess.run(command,env=env,capture_output=True,timeout=180);code=result.returncode
 (root/'stdout.log').write_bytes(result.stdout);(root/'stderr.log').write_bytes(result.stderr)
except subprocess.TimeoutExpired as e:
 timeout=True;(root/'stdout.log').write_bytes(e.stdout or b'');(root/'stderr.log').write_bytes(e.stderr or b'')
finally:
 metadata['source_model_sha256_after']=stream_sha(source)
 r=resource.getrusage(resource.RUSAGE_CHILDREN);metadata.update(exit_code=code,timeout=timeout,elapsed_seconds=time.monotonic()-start,maximum_child_rss_kib=r.ru_maxrss)
 (root/'run.json').write_text(json.dumps(metadata,indent=2,sort_keys=True)+'\n')
print(json.dumps({'exit_code':code,'timeout':timeout,'elapsed_seconds':metadata['elapsed_seconds'],'maximum_child_rss_kib':metadata['maximum_child_rss_kib']}));sys.exit(code)
