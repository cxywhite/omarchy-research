"""Continue only after the completed Arch model matrix; each phase must pass."""
import json,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
prior=ROOT/'evidence/matrix-arch4g-model-a.jsonl';data=[json.loads(l) for l in prior.read_text().splitlines()]
continuation=[json.loads(l) for l in (ROOT/'evidence/matrix-arch4g-model-a-continuation-01.jsonl').read_text().splitlines()]
assert len(continuation)==11 and all(v['exit_code']==0 for v in continuation[1:])
completed={v['job']['label'] for v in data[1:] if v['exit_code']==0}|{v['job']['original_label'] for v in continuation[1:]}
assert completed=={v['label'] for v in data[0]['plan']}
ledger=ROOT/'evidence/arch-followup-batch-01.jsonl';assert not ledger.exists()
jobs=[['stage-inference.py','arch4g','cs-arch4g-throughput-stage-01','--fixture','cs-throughput.py'],['throughput-matrix.py','arch4g'],['idle-matrix.py','arch4g'],['matrix-runner.py','arch4g','w2','--tag','a']]
with ledger.open('x',encoding='utf-8') as journal:
 for args in jobs:
  cmd=[sys.executable,'-B',str(ROOT/'scripts'/args[0])]+args[1:];start=time.monotonic()
  print(json.dumps({'starting':args}),flush=True)
  child=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8');lines=[]
  for line in child.stdout:lines.append(line);print(line.rstrip(),flush=True)
  code=child.wait();journal.write(json.dumps({'args':args,'exit_code':code,'seconds':time.monotonic()-start,'output':''.join(lines)})+'\n');journal.flush()
  if code:raise SystemExit(code)
print(json.dumps({'arch_followup_complete':True}),flush=True)
