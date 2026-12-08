"""Retain a failed model round and resume missing jobs with explicit retry labels."""
import json,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
prior=[json.loads(l) for l in (ROOT/'evidence/matrix-arch4g-model-a.jsonl').read_text().splitlines()];plan=prior[0]['plan'];successful={v['job']['label'] for v in prior[1:] if v['exit_code']==0}
jobs=[]
for job in plan:
 if job['label'] in successful:continue
 j=dict(job);j['original_label']=j['label']
 if (ROOT/'evidence'/(j['label']+'.json')).exists():j['label']+='-retry1'
 assert not (ROOT/'evidence'/(j['label']+'.json')).exists();jobs.append(j)
assert len(jobs)==10
ledger=ROOT/'evidence/matrix-arch4g-model-a-continuation-01.jsonl';assert not ledger.exists()
with ledger.open('x',encoding='utf-8') as journal:
 journal.write(json.dumps({'plan':jobs})+'\n');journal.flush()
 for index,j in enumerate(jobs):
  cmd=[sys.executable,'-B',str(ROOT/'scripts/scenario-runner.py'),'run',j['label'],'--machine','arch4g','--mode','inference','--count',str(j['threads']),'--seconds','120','--weight',str(j['weight']),'--nice',str(j['nice']),'--gate-policy','pressure-v2','--preflight-seconds','30' if index==0 else '5']
  start=time.monotonic();r=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
  journal.write(json.dumps({'job':j,'seconds':time.monotonic()-start,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr})+'\n');journal.flush()
  print(json.dumps({'completed':index+1,'total':len(jobs),'label':j['label'],'exit_code':r.returncode}),flush=True)
  if r.returncode:raise SystemExit(r.returncode)
