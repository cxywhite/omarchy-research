"""Continuous fixed arithmetic pilot; all workers inherit verified temporary scopes."""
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
assert weight==int(os.environ['EXPECTED_WEIGHT']) and nice==int(os.environ['EXPECTED_NICE'])
print('ready',flush=True)
start=float(sys.stdin.readline());end=start+5
while time.monotonic()<start:pass
before=resource.getrusage(resource.RUSAGE_SELF);before_sched=list(map(int,Path('/proc/self/schedstat').read_text().split()))
x=1;blocks=0;actual_start=time.monotonic()
while time.monotonic()<end:
 for _ in range(5000):x=(1664525*x+1013904223)&0xffffffff
 blocks+=1
after=resource.getrusage(resource.RUSAGE_SELF);after_sched=list(map(int,Path('/proc/self/schedstat').read_text().split()))
print(json.dumps(dict(pid=os.getpid(),cgroup=str(cg),weight=weight,nice=nice,affinity=sorted(os.sched_getaffinity(0)),
                     blocks=blocks,iterations=blocks*5000,checksum=x,start_lateness_ms=(actual_start-start)*1000,
                     elapsed=time.monotonic()-start,cpu_seconds=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,
                     schedstat_delta=[b-a for a,b in zip(before_sched,after_sched)])),flush=True)
'''
BACKGROUND=r'''
import json,subprocess,sys
worker=sys.argv[1]
children=[subprocess.Popen([sys.executable,'-B','-c',worker],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
for p in children:assert p.stdout.readline().strip()=='ready'
print('ready',flush=True);start=sys.stdin.readline()
for p in children:p.stdin.write(start);p.stdin.flush()
rows=[]
for p in children:
 p.stdin.close();rows.append(json.loads(p.stdout.readline()));p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
print(json.dumps(rows))
'''
def launch(weight,nice,bg):
    code=BACKGROUND if bg else WORKER
    cmd=['systemd-run','--user','--scope','-p',f'CPUWeight={weight}','-p','MemoryMax=128M','-p','TasksMax=16',
         '--','/usr/bin/env',f'EXPECTED_WEIGHT={weight}',f'EXPECTED_NICE={nice}',
         '/usr/bin/nice','-n',str(nice),sys.executable,'-B','-c',code]
    if bg:cmd.append(WORKER)
    return subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
def expected_checksum(count):
    # Compose x -> a*x+c in logarithmic time, independent of the worker loop.
    a,c=1664525,1013904223;result_a,result_c=1,0
    while count:
        if count&1:result_a,result_c=(a*result_a)&0xffffffff,(a*result_c+c)&0xffffffff
        a,c=(a*a)&0xffffffff,(a*c+c)&0xffffffff
        count>>=1
    return (result_a+result_c)&0xffffffff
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
