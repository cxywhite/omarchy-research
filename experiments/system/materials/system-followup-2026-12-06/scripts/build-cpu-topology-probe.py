"""Reuse the verified worker and observer, replacing only the scope topology."""
import ast
import hashlib
import json
from pathlib import Path

TASK=Path(__file__).resolve().parents[1]
source=TASK/'scripts/overnight-cpu-observer.py';text=source.read_text(encoding='utf-8');tree=ast.parse(text)
worker=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='WORKER' for t in n.targets))
functions='\n\n'.join(ast.get_source_segment(text,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('expected_checksum','snapshot'))
manager=r'''
import json,os,subprocess,sys
worker=sys.argv[1];settings=json.loads(sys.argv[2]);processes=[]
for setting in settings:
 env=dict(os.environ,WEIGHT='100',NICE=str(setting['nice']))
 p=subprocess.Popen(['/usr/bin/nice','-n',str(setting['nice']),sys.executable,'-B','-c',worker],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
 processes.append((setting,p))
ids=[]
for setting,p in processes:
 item=json.loads(p.stdout.readline());item['role']=setting['role'];ids.append(item)
print(json.dumps(ids),flush=True);start=sys.stdin.readline()
for setting,p in processes:p.stdin.write(start);p.stdin.flush();p.stdin.close()
results=[]
for setting,p in processes:
 item=json.loads(p.stdout.readline());item['role']=setting['role'];results.append(item);p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
print(json.dumps(results),flush=True)
'''
main=r'''
scenario=os.environ['SCENARIO'];assert scenario in ('S0','S10','MIX')
available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
assert available>3*1024*1024
if scenario=='S0':layouts=[[dict(role='fg',nice=0),dict(role='bg0',nice=0),dict(role='bg1',nice=0)]]
elif scenario=='S10':layouts=[[dict(role='fg',nice=0),dict(role='bg0',nice=10),dict(role='bg1',nice=10)]]
else:layouts=[[dict(role='fg',nice=0)],[dict(role='bg0',nice=0),dict(role='bg1',nice=10)]]
processes=[];identities=[]
for layout in layouts:
 cmd=['systemd-run','--user','--scope','-p','CPUWeight=100','-p','MemoryMax=128M','-p','TasksMax=16',
      '--',sys.executable,'-B','-c',MANAGER,WORKER,json.dumps(layout)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 identities.extend(json.loads(p.stdout.readline()));processes.append(p)
assert len(identities)==3
parents={str(Path(r['cgroup']).parent) for r in identities};assert len(parents)==1
if scenario=='MIX':assert len({r['cgroup'] for r in identities})==2
else:assert len({r['cgroup'] for r in identities})==1
start=time.monotonic()+.2
for p in processes:p.stdin.write(str(start)+'\n');p.stdin.flush();p.stdin.close()
before=snapshot(identities,start+2);after=snapshot(identities,start+10);results=[]
for p in processes:
 results.extend(json.loads(p.stdout.readline()));p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
for r in results:assert r['checksum']==expected_checksum(r['blocks']*5000)
print(json.dumps(dict(scenario=scenario,identities=identities,before=before,after=after,work=results)))
'''
script='import json,os,subprocess,sys,time\nfrom pathlib import Path\nos.sched_setaffinity(0,{0})\nWORKER='+repr(worker)+'\nMANAGER='+repr(manager)+'\n'+functions+'\n'+main
ast.parse(script)
out=TASK/'scripts/overnight-cpu-topology.py'
with out.open('x',encoding='utf-8') as f:f.write(script)
with (TASK/'analysis/overnight-cpu-topology-build.json').open('x',encoding='utf-8') as f:
    json.dump(dict(source_hash=hashlib.sha256(source.read_bytes()).hexdigest(),output_hash=hashlib.sha256(out.read_bytes()).hexdigest(),
                   unchanged=['WORKER','expected_checksum','snapshot'],changed='Coordinator chooses per-child Nice and same/split scope.'),f,indent=2)
print(str(out))
