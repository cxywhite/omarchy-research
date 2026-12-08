"""Independent external CPU accounting observer, separated from worker priority."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

os.sched_setaffinity(0,{0})
WORKER=r'''
import json,os,resource,sys,time
from pathlib import Path
os.sched_setaffinity(0,{2})
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
weight=int((cg/'cpu.weight').read_text());nice=os.getpriority(os.PRIO_PROCESS,0)
assert weight==int(os.environ['WEIGHT']) and nice==int(os.environ['NICE'])
print(json.dumps(dict(pid=os.getpid(),cgroup=str(cg),weight=weight,nice=nice)),flush=True)
start=float(sys.stdin.readline())
while time.monotonic()<start:pass
actual=time.monotonic();blocks=0;x=1
while time.monotonic()<start+12:
 for _ in range(5000):x=(1664525*x+1013904223)&0xffffffff
 blocks+=1
r=resource.getrusage(resource.RUSAGE_SELF)
print(json.dumps(dict(pid=os.getpid(),blocks=blocks,checksum=x,start_lateness_ms=(actual-start)*1000,
                     elapsed=time.monotonic()-start,cpu_total=r.ru_utime+r.ru_stime)),flush=True)
'''
BG=r'''
import json,subprocess,sys
ps=[subprocess.Popen([sys.executable,'-B','-c',sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
identities=[json.loads(p.stdout.readline()) for p in ps]
print(json.dumps(identities),flush=True);start=sys.stdin.readline()
for p in ps:p.stdin.write(start);p.stdin.flush();p.stdin.close()
results=[]
for p in ps:
 results.append(json.loads(p.stdout.readline()));p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
print(json.dumps(results),flush=True)
'''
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
matrix=[(int(os.environ['TEST_WEIGHT']),int(os.environ['TEST_NICE']))]
assert matrix[0] in ((100,0),(20,0),(100,10),(20,10))
available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
assert available>3*1024*1024
rows=[]
for weight,nice in matrix:
    fg=subprocess.Popen(command(100,0,WORKER),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    bg=subprocess.Popen(command(weight,nice,BG,[WORKER]),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    fi=json.loads(fg.stdout.readline());bi=json.loads(bg.stdout.readline());identities=[fi,*bi]
    assert fi['cgroup']!=bi[0]['cgroup']==bi[1]['cgroup']
    start=time.monotonic()+.2
    for p in (fg,bg):p.stdin.write(str(start)+'\n');p.stdin.flush();p.stdin.close()
    before=snapshot(identities,start+2);after=snapshot(identities,start+10)
    results=[json.loads(fg.stdout.readline()),*json.loads(bg.stdout.readline())]
    for p in (fg,bg):p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
    for r in results:assert r['checksum']==expected_checksum(r['blocks']*5000)
    rows.append(dict(background_weight=weight,background_nice=nice,identities=identities,before=before,after=after,work=results))
print(json.dumps(rows))
