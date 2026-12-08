"""Second CPU window first, then common controls/model/activity on Omarchy."""
import json,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
prior=[json.loads(l) for l in (ROOT/'evidence/matrix-arch4g-w2-a.jsonl').read_text().splitlines()];assert len(prior)==53 and all(v['exit_code']==0 for v in prior[1:])
ledger=ROOT/'evidence/omarchy-followup-batch-01.jsonl';assert not ledger.exists()
jobs=[['collect-guest.py','omarchy4g','cs-omarchy4g-runtime-details-01','observe-runtime-details.py'],['matrix-runner.py','omarchy4g','w2','--tag','a'],['stage-inference.py','omarchy4g','cs-omarchy4g-inference-stage-01'],['stage-inference.py','omarchy4g','cs-omarchy4g-throughput-stage-01','--fixture','cs-throughput.py'],['throughput-matrix.py','omarchy4g'],['scenario-runner.py','run','cs-omarchy4g-model-pilot-01','--machine','omarchy4g','--mode','inference','--seconds','120','--count','1','--gate-policy','pressure-v2','--preflight-seconds','5'],['model-matrix.py','omarchy4g','--tag','a'],['idle-matrix.py','omarchy4g']]
with ledger.open('x',encoding='utf-8') as journal:
 for args in jobs:
  print(json.dumps({'starting':args}),flush=True);cmd=[sys.executable,'-B',str(ROOT/'scripts'/args[0])]+args[1:];start=time.monotonic()
  child=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8');lines=[]
  for line in child.stdout:lines.append(line);print(line.rstrip(),flush=True)
  code=child.wait();journal.write(json.dumps({'args':args,'exit_code':code,'seconds':time.monotonic()-start,'output':''.join(lines)})+'\n');journal.flush()
  if code:raise SystemExit(code)
print(json.dumps({'omarchy_followup_complete':True}),flush=True)
