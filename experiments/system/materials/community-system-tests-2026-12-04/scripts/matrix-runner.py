"""Sequential bounded matrix; stop at any failure, retain all round evidence."""
import argparse,datetime,json,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('phase',choices=['w1','w2','aux']);p.add_argument('--tag',default='a');a=p.parse_args()
assert a.tag.isalnum() and len(a.tag)<=8
conditions=[('idle',0,False,100,0,'probe'),('s2',2,False,100,0,'probe'),('b2',2,True,100,0,'probe'),
            ('s4',4,False,100,0,'probe'),('b4',4,True,100,0,'probe'),('s4w',4,False,20,0,'probe'),
            ('s4n',4,False,100,10,'probe'),('s4wn',4,False,20,10,'probe'),('search0',0,False,100,0,'search'),
            ('search4',4,False,100,0,'search'),('search4w',4,False,20,0,'search'),
            ('search4n',4,False,100,10,'search'),('search4wn',4,False,20,10,'search')]
jobs=[]
if a.phase in ['w1','w2']:
 rounds=[('warm',10)]+[(str(i),30) for i in ([1,2] if a.phase=='w1' else [3,4,5])]
 for ri,(round_id,seconds) in enumerate(rounds):
  order=conditions if (ri+(a.phase=='w2'))%2==0 else list(reversed(conditions))
  for case,count,burst,weight,nice,kind in order:
   jobs.append({'case':case,'round':round_id,'mode':'cpu','seconds':seconds,'count':count,'burst':burst,'weight':weight,'nice':nice,'kind':kind})
else:
 for round_id in ['warm','1','2','3']:
  for kind,count in ([('tmpfs',1),('disk',2),('disk',1),('tmpfs',2)] if round_id in ['warm','2'] else [('disk',1),('tmpfs',2),('tmpfs',1),('disk',2)]):
   jobs.append({'case':kind+str(count),'round':round_id,'mode':'expand','seconds':16,'count':count,'kind':kind})
 for round_id in ['warm','1','2','3']:
  for kind in (['poll','event'] if round_id in ['warm','2'] else ['event','poll']):
   jobs.append({'case':kind,'round':round_id,'mode':'mechanism','seconds':10,'kind':kind})
 for round_id in ['warm','1','2','3','4','5']:
  jobs.append({'case':'lifecycle','round':round_id,'mode':'lifecycle','seconds':5})
for job in jobs:
 job['label']='cs-'+a.machine+'-'+a.phase+'-'+a.tag+'-'+job['case']+'-r'+job['round']
 assert not (ROOT/'evidence'/(job['label']+'.json')).exists(),job['label']
ledger=ROOT/'evidence'/('matrix-'+a.machine+'-'+a.phase+'-'+a.tag+'.jsonl');assert not ledger.exists()
with ledger.open('x',encoding='utf-8') as journal:
 journal.write(json.dumps({'plan':jobs,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})+'\n');journal.flush()
 for i,job in enumerate(jobs):
  cmd=[sys.executable,'-B',str(ROOT/'scripts/scenario-runner.py'),'run',job['label'],'--machine',a.machine,'--mode',job['mode'],'--seconds',str(job['seconds']),'--gate-policy','pressure-v2','--preflight-seconds','30' if i==0 else '5']
  for key in ['count','weight','nice','kind']:
   if key in job:cmd+=['--'+key,str(job[key])]
  if job.get('burst'):cmd+=['--burst']
  start=time.monotonic();r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',timeout=200)
  result={'job':job,'exit_code':r.returncode,'seconds':time.monotonic()-start,'stdout':r.stdout,'stderr':r.stderr}
  journal.write(json.dumps(result)+'\n');journal.flush()
  detail=json.loads((ROOT/'evidence'/(job['label']+'.json')).read_text(encoding='utf-8'))
  progress={'completed':i+1,'total':len(jobs),'label':job['label'],'status':detail['status'],'host_available_gib':detail['host_final']['available_bytes']/2**30}
  b=detail.get('guest_result',{})
  if b.get('foreground'):
   f=b['foreground']['result'];progress.update({'completed_requests':f['completed'],'missed':f['missed'],'p95_ms':f['p95_ms']})
  if detail.get('error'):progress['error']=detail['error']
  print(json.dumps(progress),flush=True)
  if r.returncode:raise SystemExit(r.returncode)
 print(json.dumps({'matrix_completed':True,'jobs':len(jobs),'machine':a.machine,'phase':a.phase}),flush=True)
