import ast,hashlib,json,statistics,math
from pathlib import Path
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
rows=[];checks=[]
for repeat in (1,2,3):
 folder=TASK/'evidence'/f'formal-{repeat:02}'
 rs=json.loads((folder/'results.json').read_text());assert len(rs)==6
 for r in rs:
  raw=folder/f"{r['label']}-raw.json";record=json.loads(raw.read_text(encoding='utf-8'));d=json.loads(record['stdout'])
  assert record['exit_code']==0 and hashlib.sha256(raw.read_bytes()).hexdigest()==r['raw_sha256']
  assert d['weight']==r['weight'] and d['layout']==r['layout'] and d['schedstats_enabled']=='0'
  expect={'equal0':[0,0],'mixed':[0,10],'equal10':[10,10]}[r['layout']]
  assert [i['nice'] for i in d['identities']]==[0,*expect]
  assert [i['weight'] for i in d['identities']]==[100,r['weight'],r['weight']]
  assert len({i['cgroup'] for i in d['identities']})==2
  for w in d['work']:
   count=w['blocks']*50000;a=1664525;c=1013904223;m=2**32
   expected=(pow(a,count,m)+c*((pow(a,count,m*(a-1))-1)//(a-1)))%m
   assert w['checksum']==expected
   samples=w['samples'];assert len(samples)==w['blocks']
   assert all(samples[i][1]<=samples[i+1][0] for i in range(len(samples)-1))
   complete=sum(d['before']['started']<=x<=y<=d['after']['started'] for x,y in samples)
   assert complete==r['work'][w['role']]['complete_blocks']
   latency=sorted((y-x)*1000 for x,y in samples if d['before']['started']<=x<d['after']['started'])
   for key,q in [('p50',.5),('p95',.95),('p99',.99),('max',1)]:assert r['work'][w['role']]['block_ms'][key]==latency[max(0,math.ceil(q*len(latency))-1)]
  assert abs(sum(r['shares'].values())-100)<1e-8 and r['quality']
  checks.append(dict(label=r['label'],checksum='independent modular closed-form OK',source_sha256=r['raw_sha256']))
  rows.append(r)
summary=[]
for weight in (100,20):
 for layout in ('equal0','mixed','equal10'):
  rs=[r for r in rows if r['weight']==weight and r['layout']==layout]
  def stat(f):
   vals=[f(r) for r in rs];return dict(median=statistics.median(vals),minimum=min(vals),maximum=max(vals),values=vals)
  item=dict(weight=weight,layout=layout,n=len(rs),shares={k:stat(lambda r:r['shares'][k]) for k in ('fg','bg0','bg1')},internal_bg0=stat(lambda r:r['background_internal_share']['bg0']),rates={k:stat(lambda r:r['work'][k]['iterations_per_second']) for k in ('fg','bg0','bg1')},fg_p95_ms=stat(lambda r:r['work']['fg']['block_ms']['p95']),total_rate=stat(lambda r:r['total_iterations_per_second']),samples={k:[r['work'][k]['latency_samples'] for r in rs] for k in ('fg','bg0','bg1')})
  summary.append(item)
quality=dict(rounds=len(rows),all_valid=all(r['quality'] for r in rows),max_boundary_ms=max(x for r in rows for x in r['boundary_ms']),max_read_ms=max(x for r in rows for x in r['read_ms']),max_account_discrepancy=max(r['account_discrepancy'] for r in rows),kernel=d['kernel'])
with (TASK/'analysis/summary.json').open('x',encoding='utf-8') as f:json.dump(dict(summary=summary,quality=quality,rows=rows),f,indent=2)
with (TASK/'validation/independent-check.json').open('x',encoding='utf-8') as f:json.dump(dict(quality=quality,checks=checks,scripts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (TASK/'scripts').glob('*.py')}),f,indent=2)
print(json.dumps(dict(summary=summary,quality=quality),indent=2))
