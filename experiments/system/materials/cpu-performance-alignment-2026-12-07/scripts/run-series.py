import argparse,datetime,json,runpy,subprocess,sys,hashlib
from pathlib import Path
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
p=argparse.ArgumentParser();p.add_argument('stage',choices=['pilot','window','fixed']);p.add_argument('repeat',type=int,choices=[1,2,3]);p.add_argument('--blocks',type=int,default=50);a=p.parse_args()
assert 1<=a.blocks<=300
if a.stage=='pilot':conditions=['100-equal0','20-mixed']
elif a.stage=='window':conditions=['same0','same10','idle0','idle10']
else:conditions=['100-equal0','20-equal0','100-mixed','20-mixed','100-equal10','20-equal10','same0','same10','idle0','idle10']
sequence=conditions if a.repeat==1 else list(reversed(conditions)) if a.repeat==2 else conditions[::2]+conditions[1::2]
out=TASK/'evidence'/f'{a.stage}-{a.repeat:02}';out.mkdir(exist_ok=False)
sample=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']
mode='window' if a.stage=='window' else 'fixed';rows=[]
for scenario in sequence:
 gate=sample();assert gate['available_bytes']>4*2**30
 label=f'cpu-align-{a.stage}-r{a.repeat}-{scenario}'
 cmd=[sys.executable,'-B',str(ROOT/'experiments/cross-system-lab-2026-12-04/scripts/lab-ssh.py'),label,'--port','22404','--timeout','65','--script',str(TASK/f'scripts/guest-{mode}.py'),'--command',f'env MODE={mode} SCENARIO={scenario} BLOCKS={a.blocks} python -B -']
 run=subprocess.run(cmd,capture_output=True,text=True)
 with (out/f'{label}-host.json').open('x',encoding='utf-8') as f:json.dump(dict(host=gate,exit_code=run.returncode,stderr=run.stderr),f,indent=2)
 assert run.returncode==0,(run.stdout[:2000],run.stderr)
 src=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'/f'{label}.json';raw=src.read_bytes()
 with (out/f'{label}-raw.json').open('xb') as f:f.write(raw)
 d=json.loads(json.loads(raw)['stdout'])
 for w in d['work']:
  count=w['blocks']*50000;mult=1664525;inc=1013904223;m=2**32
  expected=(pow(mult,count,m)+inc*((pow(mult,count,m*(mult-1))-1)//(mult-1)))%m
  assert w['checksum']==expected
  if mode=='fixed':assert w['completed'] and w['blocks']==a.blocks
 row=dict(label=label,scenario=scenario,stage=a.stage,repeat=a.repeat,raw_sha256=hashlib.sha256(raw).hexdigest())
 if mode=='fixed':row['seconds']={w['role']:w['release_to_complete'] for w in d['work']};row['start_lateness_ms']={w['role']:w['start_lateness_ms'] for w in d['work']}
 else:
  b=d['before'];e=d['after'];cpu=[(v['schedstat'][0]-u['schedstat'][0])/1e9 for u,v in zip(b['tasks'],e['tasks'])]
  group=sum((v['values']['usage_usec']-b['groups'][k]['values']['usage_usec'])/1e6 for k,v in e['groups'].items())
  row['shares']={i['role']:v/sum(cpu)*100 for i,v in zip(d['identities'],cpu)};row['quality']=max((v['started']-v['planned'])*1000 for v in (b,e))<100 and abs(e['started']-b['started']-8)/8<.02 and abs(group-sum(cpu))/sum(cpu)<.02
  assert row['quality']
 rows.append(row);print(json.dumps(row),flush=True)
with (out/'results.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
