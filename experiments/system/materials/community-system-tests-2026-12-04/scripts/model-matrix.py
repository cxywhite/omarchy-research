"""Run common offline model parameters, alternating normal and low-priority policy."""
import argparse,json,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('--tag',default='a');a=p.parse_args();assert a.tag.isalnum()
jobs=[]
conditions=[(t,w,n) for t in [1,2,4] for w,n in [(100,0),(20,10)]]
for ri,round_id in enumerate(['warm','1','2','3']):
 for threads,weight,nice in (conditions if ri%2==0 else list(reversed(conditions))):
  label=f'cs-{a.machine}-model-{a.tag}-t{threads}-w{weight}-r{round_id}'
  assert not (ROOT/'evidence'/(label+'.json')).exists()
  jobs.append({'label':label,'threads':threads,'weight':weight,'nice':nice,'round':round_id})
ledger=ROOT/'evidence'/f'matrix-{a.machine}-model-{a.tag}.jsonl';assert not ledger.exists()
with ledger.open('x',encoding='utf-8') as f:
 f.write(json.dumps({'plan':jobs})+'\n');f.flush()
 for index,j in enumerate(jobs):
  cmd=[sys.executable,'-B',str(ROOT/'scripts/scenario-runner.py'),'run',j['label'],'--machine',a.machine,'--mode','inference','--count',str(j['threads']),'--seconds','120','--weight',str(j['weight']),'--nice',str(j['nice']),'--gate-policy','pressure-v2','--preflight-seconds','30' if index==0 else '5']
  if a.machine=='omarchy4g':cmd+=['--inference-fixture','cs-inference-4g-v2.py']
  t=time.monotonic();r=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
  record={'job':j,'seconds':time.monotonic()-t,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr};f.write(json.dumps(record)+'\n');f.flush()
  print(json.dumps({'completed':index+1,'total':len(jobs),'label':j['label'],'exit_code':r.returncode}),flush=True)
  if r.returncode:raise SystemExit(r.returncode)
