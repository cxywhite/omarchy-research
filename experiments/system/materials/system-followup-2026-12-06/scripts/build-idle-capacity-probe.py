"""Reuse audited worker/observer for an isolated no-competitor condition."""
import ast
import hashlib
import json
from pathlib import Path

TASK=Path(__file__).resolve().parents[1]
source=TASK/'scripts/overnight-cpu-observer.py';text=source.read_text(encoding='utf-8');tree=ast.parse(text)
worker=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='WORKER' for t in n.targets))
functions='\n\n'.join(ast.get_source_segment(text,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('command','expected_checksum','snapshot'))
main=r'''
weight=int(os.environ['TEST_WEIGHT']);nice=int(os.environ['TEST_NICE']);assert (weight,nice) in ((100,0),(20,10))
available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
assert available>3*1024*1024
load_before=Path('/proc/loadavg').read_text()
p=subprocess.Popen(command(weight,nice,WORKER),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
identity=json.loads(p.stdout.readline());cg=Path(identity['cgroup']);ancestors={}
current=cg
while current.is_relative_to(Path('/sys/fs/cgroup')):
 if (current/'cpu.max').exists():ancestors[str(current)]=(current/'cpu.max').read_text().strip()
 if current==Path('/sys/fs/cgroup'):break
 current=current.parent
assert all(v.split()[0]=='max' for v in ancestors.values()),ancestors
start=time.monotonic()+.2;p.stdin.write(str(start)+'\n');p.stdin.flush();p.stdin.close()
before=snapshot([identity],start+2);after=snapshot([identity],start+10)
work=json.loads(p.stdout.readline());p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
assert work['checksum']==expected_checksum(work['blocks']*5000)
print(json.dumps(dict(weight=weight,nice=nice,identity=identity,before=before,after=after,work=work,ancestor_cpu_max=ancestors,load_before=load_before)))
'''
script='import json,os,subprocess,sys,time\nfrom pathlib import Path\nos.sched_setaffinity(0,{0})\nWORKER='+repr(worker)+'\n'+functions+'\n'+main
ast.parse(script);out=TASK/'scripts/overnight-idle-capacity.py'
with out.open('x',encoding='utf-8') as f:f.write(script)
with (TASK/'analysis/overnight-idle-capacity-build.json').open('x',encoding='utf-8') as f:
    json.dump(dict(source_hash=hashlib.sha256(source.read_bytes()).hexdigest(),output_hash=hashlib.sha256(out.read_bytes()).hexdigest(),unchanged=['WORKER','command','snapshot','expected_checksum']),f,indent=2)
print(str(out))
