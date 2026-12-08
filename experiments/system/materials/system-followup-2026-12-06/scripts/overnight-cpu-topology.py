import json,os,subprocess,sys,time
from pathlib import Path
os.sched_setaffinity(0,{0})
WORKER="\nimport json,os,resource,sys,time\nfrom pathlib import Path\nos.sched_setaffinity(0,{2})\ncg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')\nweight=int((cg/'cpu.weight').read_text());nice=os.getpriority(os.PRIO_PROCESS,0)\nassert weight==int(os.environ['WEIGHT']) and nice==int(os.environ['NICE'])\nprint(json.dumps(dict(pid=os.getpid(),cgroup=str(cg),weight=weight,nice=nice)),flush=True)\nstart=float(sys.stdin.readline())\nwhile time.monotonic()<start:pass\nactual=time.monotonic();blocks=0;x=1\nwhile time.monotonic()<start+12:\n for _ in range(5000):x=(1664525*x+1013904223)&0xffffffff\n blocks+=1\nr=resource.getrusage(resource.RUSAGE_SELF)\nprint(json.dumps(dict(pid=os.getpid(),blocks=blocks,checksum=x,start_lateness_ms=(actual-start)*1000,\n                     elapsed=time.monotonic()-start,cpu_total=r.ru_utime+r.ru_stime)),flush=True)\n"
MANAGER="\nimport json,os,subprocess,sys\nworker=sys.argv[1];settings=json.loads(sys.argv[2]);processes=[]\nfor setting in settings:\n env=dict(os.environ,WEIGHT='100',NICE=str(setting['nice']))\n p=subprocess.Popen(['/usr/bin/nice','-n',str(setting['nice']),sys.executable,'-B','-c',worker],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)\n processes.append((setting,p))\nids=[]\nfor setting,p in processes:\n item=json.loads(p.stdout.readline());item['role']=setting['role'];ids.append(item)\nprint(json.dumps(ids),flush=True);start=sys.stdin.readline()\nfor setting,p in processes:p.stdin.write(start);p.stdin.flush();p.stdin.close()\nresults=[]\nfor setting,p in processes:\n item=json.loads(p.stdout.readline());item['role']=setting['role'];results.append(item);p.wait(timeout=10);assert p.returncode==0,p.stderr.read()\nprint(json.dumps(results),flush=True)\n"
def expected_checksum(count):
    a,c=1664525,1013904223;ra,rc=1,0
    while count:
        if count&1:ra,rc=(a*ra)&0xffffffff,(a*rc+c)&0xffffffff
        a,c=(a*a)&0xffffffff,(a*c+c)&0xffffffff;count>>=1
    return (ra+rc)&0xffffffff

def snapshot(identities,planned):
    while time.monotonic()<planned:pass
    started=time.monotonic();tasks=[];groups={}
    for r in identities:
        tasks.append(dict(pid=r['pid'],time=time.monotonic(),schedstat=list(map(int,Path(f"/proc/{r['pid']}/schedstat").read_text().split()))))
        if r['cgroup'] not in groups:
            groups[r['cgroup']]=dict(time=time.monotonic(),values={k:int(v) for k,v in (x.split() for x in (Path(r['cgroup'])/'cpu.stat').read_text().splitlines())})
    return dict(planned=planned,started=started,completed=time.monotonic(),tasks=tasks,groups=groups)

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
