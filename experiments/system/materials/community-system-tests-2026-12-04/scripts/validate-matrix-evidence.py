"""Audit matched parameters and literal retained evidence without re-running tests."""
import argparse,hashlib,json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();assert a.label.replace('-','').isalnum();dest=ROOT/'validation'/(a.label+'.json');assert not dest.exists()
keys=['cpus','memory','cpuexecutioncap','vmprocpriority','graphicscontroller','vram','accelerate3d','paravirtprovider','effparavirtprovider','firmware','hpet','apic','x2apic','nested-hw-virt','hwvirtex','nestedpaging','largepages','storagecontrollertype0','storagecontrollerportcount0','storagecontrollername0']
pattern=re.compile(r'cs-(omarchy4g|arch4g)-(w[12]|aux)-a-(.+)-r([1-5])\.json$')
rows=[];hardware={};workers=set();pressure=[];input_hashes=set();fixture_readback={}
for path in sorted((ROOT/'evidence').glob('cs-*.json')):
 m=pattern.fullmatch(path.name)
 if not m:continue
 d=json.loads(path.read_text(encoding='utf-8'));assert d['status']=='passed',path.name
 raw=dict(line.split('=',1) for line in d['hardware'].splitlines() if '=' in line);h={k:raw.get(k) for k in keys}
 assert all(h[k] is not None for k in keys),h
 machine,phase,case,round_id=m.groups()
 if machine in hardware:assert hardware[machine]==h
 else:hardware[machine]=h
 b=d['guest_result'];remote=d['remote_command'];match=re.search(r'/var/lib/community-system-tests-2026-12-04/(cs-[\w-]+\.py)',remote)
 if match:fixture_readback.setdefault(machine,set()).add(match.group(1))
 if phase.startswith('w'):
  workers.add(b['worker_sha256']);fg=b['foreground']['result'];assert all(e['ok'] for e in fg['events']);assert fg['planned_count'] in [30,600]
  identity=fg['identity'];assert identity['affinity']==[2,3] and identity['controls']['cpu.weight']=='100' and identity['controls']['cpu.max']=='max 100000'
  if b.get('background'):
   bg=b['background']['result'];assert all(x['exit_code']==0 for x in bg['workers']);assert bg['identity']['controls']['cpu.weight']==str(b['parameters']['weight']);assert bg['identity']['nice']==b['parameters']['nice'];assert bg['identity']['affinity']==[2,3]
 elif case.startswith(('tmpfs','disk')):
  assert b['correct'] and b['input']['logical_bytes']==16*2**20;input_hashes.add(b['input']['sha256'])
  assert all(x['sha256']==b['input']['sha256'] for x in b['workers'])
  assert all(x['sha256']==b['input']['sha256'] for x in b['archival'])
 elif case in ['poll','event']:assert b['correct'] and len(b['events'])==50 and [x['i'] for x in b['events']]==list(range(50))
 else:assert all(json.loads(b[k]['stdout'])['count']==128 and b[k]['exit_code']==0 for k in ['fork','threads'])
 low=sum(v['pressure']['windows_low_memory'] for v in d['host_monitor']);assert low==0 and not d['stopped_by_host'];pressure.append(low)
 rows.append({'source':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'machine':machine,'phase':phase,'case':case,'round':int(round_id)})
assert len(workers)<=1 and len(input_hashes)<=1
if len(hardware)==2:assert hardware['omarchy4g']==hardware['arch4g']
result={'formal_records':len(rows),'hardware':hardware,'hardware_fields_identical':len(hardware)==2,'worker_hashes':sorted(workers),'expansion_input_hashes':sorted(input_hashes),'fixture_names':{k:sorted(v) for k,v in fixture_readback.items()},'host_low_memory_samples':sum(pressure),'records':rows,'passed':True}
with dest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==result;print(json.dumps({k:v for k,v in result.items() if k not in ['hardware','records']}))
