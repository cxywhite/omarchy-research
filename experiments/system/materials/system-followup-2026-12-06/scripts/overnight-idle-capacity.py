import json,os,subprocess,sys,time
from pathlib import Path
os.sched_setaffinity(0,{0})
WORKER="\nimport json,os,resource,sys,time\nfrom pathlib import Path\nos.sched_setaffinity(0,{2})\ncg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')\nweight=int((cg/'cpu.weight').read_text());nice=os.getpriority(os.PRIO_PROCESS,0)\nassert weight==int(os.environ['WEIGHT']) and nice==int(os.environ['NICE'])\nprint(json.dumps(dict(pid=os.getpid(),cgroup=str(cg),weight=weight,nice=nice)),flush=True)\nstart=float(sys.stdin.readline())\nwhile time.monotonic()<start:pass\nactual=time.monotonic();blocks=0;x=1\nwhile time.monotonic()<start+12:\n for _ in range(5000):x=(1664525*x+1013904223)&0xffffffff\n blocks+=1\nr=resource.getrusage(resource.RUSAGE_SELF)\nprint(json.dumps(dict(pid=os.getpid(),blocks=blocks,checksum=x,start_lateness_ms=(actual-start)*1000,\n                     elapsed=time.monotonic()-start,cpu_total=r.ru_utime+r.ru_stime)),flush=True)\n"
def command(weight,nice,code,extra=()):
    return ['systemd-run','--user','--scope','-p',f'CPUWeight={weight}','-p','MemoryMax=128M','-p','TasksMax=16',
            '--','/usr/bin/env',f'WEIGHT={weight}',f'NICE={nice}','/usr/bin/nice','-n',str(nice),sys.executable,'-B','-c',code,*extra]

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
