import hashlib,json,math,statistics
from pathlib import Path
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
def quant(v,p):
 s=sorted(v);return s[max(0,math.ceil(len(s)*p)-1)]
def stats(v):return dict(mean=statistics.mean(v),minimum=min(v),maximum=max(v),n=len(v),values=v)
def verify(w):
 n=w['blocks']*50000;a=1664525;c=1013904223;m=2**32
 expected=(pow(a,n,m)+c*((pow(a,n,m*(a-1))-1)//(a-1)))%m
 assert w['checksum']==expected
 assert len(w['samples'])==w['blocks']
 assert all(x<=y for x,y in w['samples']) and all(w['samples'][i][1]<=w['samples'][i+1][0] for i in range(w['blocks']-1))
windows=[];fixed=[];manifest=[]
inputs=[]
for rep in (1,2,3):
 old=ROOT/f'experiments/cpu-nice-metrics-2026-12-07/evidence/formal-{rep:02}'
 for metric in json.loads((old/'results.json').read_text(encoding='utf-8')):
  inputs.append((old/f"{metric['label']}-raw.json",'window',rep,f"{metric['weight']}-{metric['layout']}",'prior-daytime-18'))
 for stage in ('window','fixed'):
  folder=TASK/f'evidence/{stage}-{rep:02}'
  for metric in json.loads((folder/'results.json').read_text(encoding='utf-8')):inputs.append((folder/f"{metric['label']}-raw.json",stage,rep,metric['scenario'],'new-alignment'))
for path,mode,rep,scenario,series in inputs:
 raw=path.read_bytes();record=json.loads(raw);assert record['exit_code']==0;d=json.loads(record['stdout'])
 manifest.append(dict(path=str(path.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest()))
 for w in d['work']:verify(w)
 if mode=='window':
  b=d['before'];e=d['after'];duration=e['started']-b['started'];cpu={i['role']:(v['schedstat'][0]-u['schedstat'][0])/1e9 for i,u,v in zip(d['identities'],b['tasks'],e['tasks'])};total=sum(cpu.values())
  gt=sum((v['values']['usage_usec']-b['groups'][k]['values']['usage_usec'])/1e6 for k,v in e['groups'].items())
  boundary=max((s['started']-s['planned'])*1000 for s in (b,e));difference=abs(gt-total)/total
  assert boundary<100 and abs(duration-8)/8<.02 and difference<.02
  per={}
  for w in d['work']:
   complete=[(x,y) for x,y in w['samples'] if b['started']<=x<=y<=e['started']]
   lat=[(y-x)*1000 for x,y in w['samples'] if b['started']<=x<e['started']]
   per[w['role']]=dict(cpu_seconds=cpu[w['role']],share=cpu[w['role']]/total*100,cpu_utilization=cpu[w['role']]/duration*100,iterations_per_second=len(complete)*50000/duration,complete_blocks=len(complete),latency_samples=len(lat),block_mean_ms=statistics.mean(lat),block_p50_ms=quant(lat,.5),block_p95_ms=quant(lat,.95),block_p99_ms=quant(lat,.99),block_max_ms=max(lat),end_crossing=sum(x<e['started']<y for x,y in w['samples']))
  windows.append(dict(scenario=scenario,repeat=rep,series=series,roles=per,total_rate=sum(p['iterations_per_second'] for p in per.values()),boundary_ms=boundary,account_difference=difference,source=str(path.relative_to(ROOT))))
 else:
  roles={};first=min(w['end'] for w in d['work']);last=max(w['end'] for w in d['work']);planned=d['work'][0]['planned_start'];assert all(w['planned_start']==planned and w['target_blocks']==200 and w['completed'] for w in d['work'])
  for w in d['work']:
   lat=[(y-x)*1000 for x,y in w['samples']];pre=sum(y<=first for x,y in w['samples']);post=sum(x>=first for x,y in w['samples']);cross=sum(x<first<y for x,y in w['samples'])
   roles[w['role']]=dict(release_to_complete_s=w['release_to_complete'],actual_start_to_complete_s=w['active_elapsed'],start_lateness_ms=w['start_lateness_ms'],cpu_seconds=w['cpu_seconds'],iterations=10000000,iterations_per_second=10000000/w['release_to_complete'],block_mean_ms=statistics.mean(lat),block_p50_ms=quant(lat,.5),block_p95_ms=quant(lat,.95),block_p99_ms=quant(lat,.99),block_max_ms=max(lat),completed_blocks_at_first_exit=pre,complete_blocks_after_first_exit=post,crossing_first_exit=cross,pre_rate=pre*50000/(first-planned),post_rate=post*50000/(w['end']-first) if w['end']>first else None)
  fixed.append(dict(scenario=scenario,repeat=rep,roles=roles,first_completed_role=[w['role'] for w in d['work'] if w['end']==first],first_exit_s=first-planned,all_done_s=last-planned,system_rate=10000000*len(roles)/(last-planned),source=str(path.relative_to(ROOT))))
def summarize(rows):
 summaries=[]
 for scenario in dict.fromkeys(r['scenario'] for r in rows):
  rs=[r for r in rows if r['scenario']==scenario];assert len(rs)==3;roles={}
  for role in rs[0]['roles']:
   roles[role]={k:stats([r['roles'][role][k] for r in rs if r['roles'][role][k] is not None]) for k in rs[0]['roles'][role] if any(r['roles'][role][k] is not None for r in rs)}
  item=dict(scenario=scenario,roles=roles)
  for k in ('total_rate','all_done_s','system_rate','first_exit_s'):
   if k in rs[0]:item[k]=stats([r[k] for r in rs])
  summaries.append(item)
 return summaries
result=dict(window_summary=summarize(windows),fixed_summary=summarize(fixed),window_rows=windows,fixed_rows=fixed,sources=manifest,window_count=len(windows),fixed_count=len(fixed),statistics='Arithmetic mean of three per-run values; per-run percentiles independently computed; original anomalous run retained.')
assert len(windows)==30 and len(fixed)==30
with (TASK/'analysis/aligned-results.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
with (TASK/'validation/calculation-audit.json').open('x',encoding='utf-8') as f:json.dump(dict(source_count=len(manifest),all_checksums_verified=True,all_fixed_work_equal=True,all_window_quality=True,sources=manifest),f,indent=2)
for item in result['fixed_summary']:print(item['scenario'],{k:round(v['release_to_complete_s']['mean'],3) for k,v in item['roles'].items()},'all',round(item['all_done_s']['mean'],3))
