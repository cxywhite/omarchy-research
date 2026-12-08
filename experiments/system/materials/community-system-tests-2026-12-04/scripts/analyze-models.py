"""Per-round model and overlapping foreground metrics, excluding warmups."""
import argparse,csv,json,math,pathlib,re,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();assert a.label.replace('-','').isalnum();target=ROOT/'analysis'/a.label;assert not target.exists()
pattern=re.compile(r'cs-(omarchy4g|arch4g)-model-a-t([124])-w(100|20)-r([123])(?:-retry1)?\.json$');rows=[];failures=[]
for path in sorted((ROOT/'evidence').glob('cs-*-model-a-*.json')):
 match=pattern.fullmatch(path.name)
 if not match:continue
 d=json.loads(path.read_text());machine,threads,weight,round_id=match.groups()
 if d['status']!='passed':failures.append({'source':path.name,'status':d['status'],'error':d.get('error')});continue
 b=d['guest_result'];m=b['model'];fg=b['foreground']['result'];events=fg['events'];assert events
 origin=events[0]['planned']-events[0]['sequence']*.05;low=max(0,math.ceil((m['start']-origin)/.05));high=math.ceil((m['end']-origin)/.05);planned=high-low
 overlap=[e for e in events if low<=e['sequence']<high];lat=sorted((e['end']-e['planned'])*1000 for e in overlap);assert lat and planned>0
 pct=lambda fraction:lat[max(0,math.ceil(fraction*len(lat))-1)]
 pp=next(v for v in m['bench'] if v['n_prompt']==512);tg=next(v for v in m['bench'] if v['n_gen']==64)
 assert pp['n_threads']==int(threads) and pp['n_gpu_layers']==0 and pp['n_ubatch']==128 and pp['poll']==0
 identity=m['identity'];assert identity['controls']['cpu.weight']==weight and identity['nice']==(10 if weight=='20' else 0)
 assert all(c['affinity']==[2,3] and c['nice']==identity['nice'] for c in m['child_identities'])
 assert pathlib.PurePosixPath(identity['cgroup']).parent==pathlib.PurePosixPath(fg['identity']['cgroup']).parent
 fields=dict(x.split() for x in m['after']['memory.stat'].splitlines());host=d['host_monitor']
 row={'machine':machine,'threads':int(threads),'weight':int(weight),'nice':identity['nice'],'round':int(round_id),'source':path.name,'pp_tokens_s':pp['avg_ts'],'tg_tokens_s':tg['avg_ts'],'model_call_seconds':m['end']-m['start'],'model_cpu_seconds':m['child_cpu_seconds'],'model_peak_rss_mib':m['child_maxrss_kib']/1024,'group_memory_peak_mib':int(m['after']['memory.peak'])/2**20,'group_file_mib':int(fields['file'])/2**20,'fg_planned_during_model':planned,'fg_completed_during_model':len(overlap),'fg_completion_percent':100*len(overlap)/planned,'fg_p50_ms':pct(.5),'fg_p95_ms':pct(.95),'fg_p99_ms':pct(.99),'host_low_memory_samples':sum(x['pressure']['windows_low_memory'] for x in host),'host_min_available_gib':min(x['available_bytes'] for x in host)/2**30,'host_max_page_output_mib_s':max((x['pressure']['pages_output_s'] or 0)*4096/2**20 for x in host)}
 rows.append(row)
summary=[]
for key in sorted({(r['machine'],r['threads'],r['weight']) for r in rows}):
 group=[r for r in rows if (r['machine'],r['threads'],r['weight'])==key];item=dict(zip(['machine','threads','weight'],key));item['n']=len(group)
 for metric in ['pp_tokens_s','tg_tokens_s','model_call_seconds','model_peak_rss_mib','group_memory_peak_mib','fg_completion_percent','fg_p95_ms']:
  vals=[r[metric] for r in group];item[metric]={'median':statistics.median(vals),'min':min(vals),'max':max(vals)}
 summary.append(item)
target.mkdir()
for name,value in [('rounds.json',rows),('summary.json',summary),('failed-rounds.json',failures)]:
 path=target/name
 with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
 assert json.loads(path.read_text())==value
if rows:
 with (target/'rounds.csv').open('x',encoding='utf-8-sig',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
print(json.dumps({'rounds':len(rows),'groups':len(summary),'failed':len(failures)}))
