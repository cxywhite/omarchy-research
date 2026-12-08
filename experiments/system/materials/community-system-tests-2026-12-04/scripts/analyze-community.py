"""Summarize formal rounds without pooling requests across repetitions."""
import argparse,csv,json,pathlib,re,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();assert a.label.replace('-','').isalnum()
dest=ROOT/'analysis'/a.label;assert not dest.exists();dest.mkdir()
cpu=[];expansion=[];mechanism=[];lifecycle=[];failures=[]
pattern=re.compile(r'cs-(omarchy4g|arch4g)-(w1|w2)-a-(.+)-r([1-5])\.json$')
aux=re.compile(r'cs-(omarchy4g|arch4g)-aux-a-(.+)-r([1-5])\.json$')
for path in sorted((ROOT/'evidence').glob('cs-*.json')):
 match=pattern.fullmatch(path.name);other=aux.fullmatch(path.name)
 if not match and not other:continue
 d=json.loads(path.read_text(encoding='utf-8'));meta={'source':path.name,'status':d['status']}
 if d['status']!='passed':failures.append(meta|{'error':d.get('error')});continue
 b=d['guest_result'];samples=d.get('host_monitor',[])
 host={'host_preflight_cpu_percent':d.get('host_gate',{}).get('cpu_percent'),
       'host_min_available_gib':min(s['available_bytes'] for s in samples)/2**30,
       'host_low_memory_samples':sum(s.get('pressure',{}).get('windows_low_memory',False) for s in samples),
       'host_max_page_output_mib_s':max((s.get('pressure',{}).get('pages_output_s') or 0)*4096/2**20 for s in samples)}
 if match:
  machine,window,condition,round_id=match.groups();fg=b['foreground']['result'];bg=b.get('background',{}).get('result')
  row=meta|host|{'machine':machine,'window':window,'condition':condition,'round':int(round_id),'seconds':b['parameters']['seconds'],
     'p50_ms':fg['p50_ms'],'p95_ms':fg['p95_ms'],'p99_ms':fg['p99_ms'],'completed':fg['completed'],'planned':fg['planned_count'],
     'missed':fg['missed'],'missed_percent':100*fg['missed']/fg['planned_count'],'over50':fg['over_ms']['50'],
     'over100':fg['over_ms']['100'],'over250':fg['over_ms']['250'],'foreground_cpu_s':fg['cpu_seconds'],
     'background_blocks_per_second':bg['blocks']/b['parameters']['seconds'] if bg else None,
     'foreground_weight':fg['identity']['controls']['cpu.weight'],'background_weight':bg['identity']['controls']['cpu.weight'] if bg else None,
     'background_nice':bg['identity']['nice'] if bg else None,'foreground_affinity':fg['identity']['affinity'],
     'same_parent':pathlib.PurePosixPath(fg['identity']['cgroup']).parent==pathlib.PurePosixPath(bg['identity']['cgroup']).parent if bg else True}
  row['completion_percent']=100*fg['completed']/fg['planned_count']
  row['unserved']=fg['planned_count']-fg['completed']
  row['unserved_percent']=100*row['unserved']/fg['planned_count']
  row['tail_unserved']=row['unserved']-fg['missed']
  row['host_runtime_cpu_percent']=100*(1-(samples[-1]['idle_ticks']-samples[0]['idle_ticks'])/(samples[-1]['total_ticks']-samples[0]['total_ticks']))
  assert row['tail_unserved']>=0
  assert row['foreground_affinity']==[2,3] and row['foreground_weight']=='100' and row['same_parent']
  cpu.append(row)
 else:
  machine,condition,round_id=other.groups();base=meta|host|{'machine':machine,'condition':condition,'round':int(round_id)}
  if condition.startswith(('tmpfs','disk')):
   m=b['after']['memory'];stats={k:int(v) for k,v in (line.split() for line in m['memory.stat'].splitlines())}
   expansion.append(base|{'cgroup_peak_mib':int(m['memory.peak'])/2**20,'file_mib':stats['file']/2**20,'shmem_mib':stats['shmem']/2**20,
                         'anon_mib':stats['anon']/2**20,'logical_mib_each':b['input']['logical_bytes']/2**20,'workers':len(b['workers']),
                         'decode_seconds_max':max(w['decode_s'] for w in b['workers']),'sync_seconds_max':max(w['sync_s'] for w in b['workers']),
                         'output_mib':sum(w['output_bytes'] for w in b['workers'])/2**20,'correct':b['correct']})
  elif condition in ['poll','event']:
   lat=sorted((e['received']-e['sent'])*1000 for e in b['events'])
   mechanism.append(base|{'events':len(b['events']),'expected':b['expected'],'checks':b['checks'],'cpu_seconds':b['cpu_seconds'],
                         'context_switches':b['nvcsw'],'p50_ms':statistics.median(lat),'p95_ms':lat[max(0,__import__('math').ceil(.95*len(lat))-1)],'correct':b['correct']})
  else:
   lifecycle.append(base|{'fork':json.loads(b['fork']['stdout']),'threads':json.loads(b['threads']['stdout'])})
def aggregates(rows,keys,metrics):
 groups={}
 for row in rows:groups.setdefault(tuple(row[k] for k in keys),[]).append(row)
 result=[]
 for key,values in sorted(groups.items()):
  item=dict(zip(keys,key));item['n']=len(values)
  for metric in metrics:
   x=[r[metric] for r in values if r[metric] is not None]
   item[metric]={'median':statistics.median(x),'min':min(x),'max':max(x)} if x else None
  result.append(item)
 return result
summary={'cpu':aggregates(cpu,['machine','condition'],['p95_ms','p99_ms','missed_percent','completion_percent','unserved_percent','background_blocks_per_second']),
         'cpu_by_window':aggregates(cpu,['machine','window','condition'],['p95_ms','missed_percent','completion_percent','unserved_percent','background_blocks_per_second']),
         'expansion':aggregates(expansion,['machine','condition'],['cgroup_peak_mib','file_mib','shmem_mib','decode_seconds_max']),
         'mechanism':aggregates(mechanism,['machine','condition'],['checks','cpu_seconds','context_switches','p50_ms','p95_ms']),
         'counts':{'cpu':len(cpu),'expansion':len(expansion),'mechanism':len(mechanism),'lifecycle':len(lifecycle),'failed_formal':len(failures)}}
rows={'cpu':cpu,'expansion':expansion,'mechanism':mechanism,'lifecycle':lifecycle,'failed_formal':failures}
for name,value in [('rounds.json',rows),('summary.json',summary)]:
 target=dest/name
 with target.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
 assert json.loads(target.read_text(encoding='utf-8'))==value
for name,values in [('cpu-rounds.csv',cpu),('expansion-rounds.csv',expansion),('mechanism-rounds.csv',mechanism)]:
 if not values:continue
 with (dest/name).open('x',encoding='utf-8-sig',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(values[0]));writer.writeheader();writer.writerows(values)
print(json.dumps(summary['counts']))
