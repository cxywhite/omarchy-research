"""Continue after the admission-only model pilot failure; retain all previous evidence."""
import json,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
assert json.loads((ROOT/'evidence/cs-omarchy4g-model-pilot-01.json').read_text(encoding='utf-8'))['status']=='failed'
rows=[json.loads(l) for l in (ROOT/'evidence/matrix-omarchy4g-throughput-a.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(rows)==9 and all(v['exit_code']==0 for v in rows[1:])
assert (ROOT/'validation/model-admission-revision-01.json').is_file()
ledger=ROOT/'evidence/omarchy-model-followup-02.jsonl';assert not ledger.exists()
jobs=[['stage-inference.py','omarchy4g','cs-omarchy4g-inference-stage-02','--fixture','cs-inference-4g-v2.py'],['scenario-runner.py','run','cs-omarchy4g-model-pilot-02','--machine','omarchy4g','--mode','inference','--seconds','120','--count','1','--gate-policy','pressure-v2','--preflight-seconds','5','--inference-fixture','cs-inference-4g-v2.py'],['model-matrix.py','omarchy4g','--tag','a'],['idle-matrix.py','omarchy4g']]
with ledger.open('x',encoding='utf-8') as journal:
 for args in jobs:
  print(json.dumps({'starting':args}),flush=True);start=time.monotonic()
  child=subprocess.Popen([sys.executable,'-B',str(ROOT/'scripts'/args[0])]+args[1:],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8');lines=[]
  for line in child.stdout:lines.append(line);print(line.rstrip(),flush=True)
  code=child.wait();journal.write(json.dumps({'args':args,'exit_code':code,'seconds':time.monotonic()-start,'output':''.join(lines)})+'\n');journal.flush()
  if code:raise SystemExit(code)
print(json.dumps({'omarchy_remaining_complete':True}),flush=True)
