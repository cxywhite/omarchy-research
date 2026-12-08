import argparse,datetime,json,math,statistics,subprocess,sys,runpy,hashlib
from pathlib import Path
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
p=argparse.ArgumentParser();p.add_argument('stage',choices=['pilot','formal']);p.add_argument('repeat',type=int,choices=[1,2,3]);a=p.parse_args()
conditions=[(100,'equal0'),(20,'equal0'),(100,'mixed'),(20,'mixed'),(100,'equal10'),(20,'equal10')]
if a.stage=='pilot':sequence=[(100,'equal0'),(20,'mixed')]
else:sequence={1:conditions,2:list(reversed(conditions)),3:[conditions[i] for i in (3,0,5,2,1,4)]}[a.repeat]
out=TASK/'evidence'/f'{a.stage}-{a.repeat:02}';out.mkdir(exist_ok=False)
sample=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']
def percentile(values,q):
 values=sorted(values);return values[max(0,math.ceil(q*len(values))-1)] if values else None
rows=[]
for weight,layout in sequence:
 host=sample();assert host['available_bytes']>4*2**30
 label=f'cpu-nice-metrics-{a.stage}-r{a.repeat}-w{weight}-{layout}'
 cmd=[sys.executable,'-B',str(ROOT/'experiments/cross-system-lab-2026-12-04/scripts/lab-ssh.py'),label,'--port','22404','--timeout','45','--script',str(TASK/'scripts/guest-probe.py'),'--command',f'env BG_WEIGHT={weight} NICE_LAYOUT={layout} python -B -']
 run=subprocess.run(cmd,capture_output=True,text=True)
 with (out/f'{label}-host.json').open('x',encoding='utf-8') as f:json.dump(dict(host=host,exit_code=run.returncode,stderr=run.stderr),f,indent=2)
 assert run.returncode==0,(run.stdout[:2000],run.stderr)
 raw=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'/f'{label}.json'
 with (out/f'{label}-raw.json').open('xb') as f:f.write(raw.read_bytes())
 record=json.loads(raw.read_text(encoding='utf-8'));d=json.loads(record['stdout']);b=d['before'];e=d['after']
 cpu={i['role']:(y['schedstat'][0]-x['schedstat'][0])/1e9 for i,x,y in zip(d['identities'],b['tasks'],e['tasks'])}
 total=sum(cpu.values());duration=e['started']-b['started']
 gt=sum((v['values']['usage_usec']-b['groups'][k]['values']['usage_usec'])/1e6 for k,v in e['groups'].items())
 boundary=[(s['started']-s['planned'])*1000 for s in (b,e)]
 quality=max(boundary)<100 and abs(duration-8)/8<.02 and abs(gt-total)/total<.02
 work={}
 for r in d['work']:
  samples=r['samples'];inside=[(x,y) for x,y in samples if x>=b['started'] and y<=e['started']]
  lat=[(y-x)*1000 for x,y in samples if b['started']<=x<e['started']]
  assert all(x<=y for x,y in samples) and all(samples[j][1]<=samples[j+1][0] for j in range(len(samples)-1))
  work[r['role']]=dict(complete_blocks=len(inside),iterations_per_second=len(inside)*50000/duration,latency_samples=len(lat),block_ms={key:percentile(lat,q) for key,q in [('p50',.5),('p95',.95),('p99',.99),('max',1)]},end_crossing_blocks=sum(x<e['started']<y for x,y in samples),start_crossing_blocks=sum(x<b['started']<y for x,y in samples),checksum=r['checksum'])
 def pressure(s):return {line.split()[0]:int(line.split('total=')[1]) for line in s.splitlines()}
 psi={k:{q:pressure(v['pressure'])[q]-pressure(b['groups'][k]['pressure'])[q] for q in ('some','full')} for k,v in e['groups'].items()}
 row=dict(label=label,weight=weight,layout=layout,repeat=a.repeat,cpu_seconds=cpu,shares={k:v/total*100 for k,v in cpu.items()},background_internal_share={k:cpu[k]/(cpu['bg0']+cpu['bg1'])*100 for k in ('bg0','bg1')},work=work,total_iterations_per_second=sum(v['iterations_per_second'] for v in work.values()),window_seconds=duration,boundary_ms=boundary,read_ms=[(s['completed']-s['started'])*1000 for s in (b,e)],account_discrepancy=abs(gt-total)/total,pressure_delta_us=psi,quality=quality,raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest())
 rows.append(row)
 with (out/f'{label}-metrics.json').open('x',encoding='utf-8') as f:json.dump(row,f,indent=2)
 print(json.dumps(dict(label=label,shares=row['shares'],fg_block_p95_ms=work['fg']['block_ms']['p95'],bg1_blocks=work['bg1']['complete_blocks'],total_iterations_per_second=row['total_iterations_per_second'],quality=quality)),flush=True)
 assert quality,row
with (out/'results.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
