"""Describe existing-session activity; never rank unmatched desktop and CLI baselines."""
import argparse,json,pathlib,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();assert a.label.replace('-','').isalnum();dest=ROOT/'analysis'/a.label;assert not dest.exists();results=[]
for machine in ['omarchy4g','arch4g']:
 ledger=ROOT/'evidence'/f'matrix-{machine}-idle-a.jsonl'
 if not ledger.exists():continue
 logs=[json.loads(l) for l in ledger.read_text().splitlines()]
 for record in logs:
  if 'host_vm_samples' not in record:continue
  label=record['label'];assert record['exit_code']==0
  d=json.loads((ROOT/'evidence'/(label+'-export.json')).read_text());b=json.loads(d['remote']['stdout']);s=b['samples'];first,last=s[0],s[-1];duration=last['time']-first['time'];processes=[]
  for pid,current in last['processes'].items():
   old=first['processes'].get(pid)
   if not old or old['start']!=current['start']:continue
   io=lambda t:{k:int(v) for k,v in (line.split(':',1) for line in t.splitlines() if ':' in line) if v.strip().isdigit()}
   oldio=io(old['io']);newio=io(current['io'])
   processes.append({'comm':current['comm'],'cpu_one_core_percent':100*(current['ticks']-old['ticks'])/duration/logs[0]['units']['clock_ticks'],'voluntary_switches':current['voluntary']-old['voluntary'],'involuntary_switches':current['involuntary']-old['involuntary'],'rss_mib':current['rss_pages']*logs[0]['units']['page_size']/2**20,'read_bytes':newio.get('read_bytes',0)-oldio.get('read_bytes',0),'write_bytes':newio.get('write_bytes',0)-oldio.get('write_bytes',0)})
  memory=[int(next(l.split()[1] for l in v['memory'].splitlines() if l.startswith('MemAvailable:')))/1024 for v in s]
  h=record['host_vm_samples'];span=h[-1]['time']-h[0]['time'];cpu=sum(h[-1]['cpu'][k]-h[0]['cpu'][k] for k in ['user','system'])
  results.append({'machine':machine,'label':label,'guest_seconds':duration,'session':logs[0]['guest_session'],'guest_min_available_mib':min(memory),'guest_median_available_mib':statistics.median(memory),'host_vm_cpu_one_core_percent':100*cpu/span,'host_vm_cpu_capacity_percent':100*cpu/span/logs[0]['host_logical_cpus'],'host_vm_median_rss_mib':statistics.median(v['memory']['rss'] for v in h)/2**20,'host_vm_window_seconds':span,'processes':sorted(processes,key=lambda v:v['cpu_one_core_percent'],reverse=True)})
dest.mkdir();p=dest/'rounds.json'
with p.open('x',encoding='utf-8') as f:json.dump(results,f,indent=2)
assert json.loads(p.read_text())==results;print(json.dumps({'observations':len(results)}))
