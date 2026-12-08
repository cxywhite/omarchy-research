"""Alternate same-parent weight 100/20 with continuous bounded work."""
import argparse,json,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);a=p.parse_args()
ledger=ROOT/'evidence'/f'matrix-{a.machine}-throughput-a.jsonl';assert not ledger.exists()
jobs=[]
for index,round_id in enumerate(['warm','1','2','3']):
 for weight in ([100,20] if index%2==0 else [20,100]):
  label=f'cs-{a.machine}-throughput-a-w{weight}-r{round_id}';assert not (ROOT/'evidence'/(label+'.json')).exists()
  jobs.append({'label':label,'weight':weight,'round':round_id,'seconds':5 if round_id=='warm' else 15})
with ledger.open('x',encoding='utf-8') as journal:
 journal.write(json.dumps({'plan':jobs})+'\n');journal.flush()
 for index,j in enumerate(jobs):
  cmd=[sys.executable,'-B',str(ROOT/'scripts/scenario-runner.py'),'run',j['label'],'--machine',a.machine,'--mode','throughput','--count','4','--seconds',str(j['seconds']),'--weight',str(j['weight']),'--gate-policy','pressure-v2','--preflight-seconds','5']
  t=time.monotonic();r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
  journal.write(json.dumps({'job':j,'exit_code':r.returncode,'seconds':time.monotonic()-t,'stdout':r.stdout,'stderr':r.stderr})+'\n');journal.flush()
  print(json.dumps({'completed':index+1,'total':len(jobs),'label':j['label'],'exit_code':r.returncode}),flush=True)
  if r.returncode:raise SystemExit(r.returncode)
