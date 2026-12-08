"""Reuse audited scope launchers, replace startup-sensitive measurement worker."""
import ast
import hashlib
import json
from pathlib import Path

TASK=Path(__file__).resolve().parents[1]
source=TASK/'scripts/overnight-cpu-share-pilot.py'
text=source.read_text(encoding='utf-8');tree=ast.parse(text)
background=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='BACKGROUND' for t in n.targets))
functions='\n\n'.join(ast.get_source_segment(text,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('launch','expected_checksum'))
worker=r'''
import json,os,resource,sys,time
from pathlib import Path
os.sched_setaffinity(0,{2})
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
weight=int((cg/'cpu.weight').read_text());nice=os.getpriority(os.PRIO_PROCESS,0)
assert weight==int(os.environ['EXPECTED_WEIGHT']) and nice==int(os.environ['EXPECTED_NICE'])
assert int((cg/'memory.max').read_text())==128*2**20
print('ready',flush=True);start=float(sys.stdin.readline())
while time.monotonic()<start:pass
actual_start=time.monotonic();x=1;blocks=0;marks=[]
def mark():
 r=resource.getrusage(resource.RUSAGE_SELF)
 return dict(timestamp=time.monotonic(),blocks=blocks,cpu=r.ru_utime+r.ru_stime,
             schedstat=list(map(int,Path('/proc/self/schedstat').read_text().split())))
while time.monotonic()<start+11:
 for _ in range(5000):x=(1664525*x+1013904223)&0xffffffff
 blocks+=1
 if not marks and time.monotonic()>=start+2:marks.append(mark())
 if len(marks)==1 and time.monotonic()>=start+10:marks.append(mark())
assert len(marks)==2
a,b=marks
print(json.dumps(dict(pid=os.getpid(),cgroup=str(cg),weight=weight,nice=nice,affinity=sorted(os.sched_getaffinity(0)),
                     total_blocks=blocks,iterations=blocks*5000,checksum=x,start_lateness_ms=(actual_start-start)*1000,
                     planned_window=[start+2,start+10],marks=marks,window_seconds=b['timestamp']-a['timestamp'],
                     window_blocks=b['blocks']-a['blocks'],cpu_seconds=b['cpu']-a['cpu'],
                     schedstat_delta=[y-z for z,y in zip(a['schedstat'],b['schedstat'])],
                     boundary_error_ms=[(a['timestamp']-start-2)*1000,(b['timestamp']-start-10)*1000])),flush=True)
'''
main=r'''
rows=[]
for weight,nice in [(100,0),(20,10),(20,10),(100,0)]:
 fg=launch(100,0,False);bg=launch(weight,nice,True)
 for p in (fg,bg):assert p.stdout.readline().strip()=='ready'
 start=time.monotonic()+.2
 for p in (fg,bg):p.stdin.write(str(start)+'\n');p.stdin.flush();p.stdin.close()
 foreground=json.loads(fg.stdout.readline());background=json.loads(bg.stdout.readline())
 for p in (fg,bg):p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
 for r in [foreground,*background]:assert r['checksum']==expected_checksum(r['iterations'])
 assert foreground['cgroup']!=background[0]['cgroup']==background[1]['cgroup']
 rows.append(dict(background_weight=weight,background_nice=nice,foreground=foreground,background=background))
print(json.dumps(rows))
'''
output=TASK/'scripts/overnight-cpu-window-probe.py'
script='import json,os,subprocess,sys,time\nos.sched_setaffinity(0,{0})\nWORKER='+repr(worker)+'\nBACKGROUND='+repr(background)+'\n'+functions+'\n'+main
ast.parse(script)
with output.open('x',encoding='utf-8') as f:f.write(script)
manifest=dict(launcher_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
              preserved_helpers=['launch','expected_checksum','BACKGROUND'],changed='Worker measures at common 2s and 10s marks; all workers continue until 11s.')
with (TASK/'analysis/overnight-cpu-window-build.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
print(json.dumps(manifest))
