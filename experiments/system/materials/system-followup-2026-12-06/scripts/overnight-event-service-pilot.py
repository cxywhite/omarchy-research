"""Bounded real pipe-arrival service pilot with fixed external request generator."""
import hashlib
import json
import os
import subprocess
import sys
import time

os.sched_setaffinity(0,{0})
FG=r'''
import hashlib,json,os,resource,sys,time
from pathlib import Path
os.sched_setaffinity(0,{2})
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
assert (cg/'cpu.weight').read_text().strip()=='100'
print('ready',flush=True)
rows=[];before=resource.getrusage(resource.RUSAGE_SELF)
for line in sys.stdin:
 item=json.loads(line);started=time.monotonic()
 data=str(item['index']).encode()
 for _ in range(1000):data=hashlib.sha256(data).digest()
 item.update(started=started,completed=time.monotonic(),sha256=data.hex());rows.append(item)
after=resource.getrusage(resource.RUSAGE_SELF)
print(json.dumps(dict(cgroup=str(cg),cpu_seconds=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,requests=rows)))
'''
WORKER=r'''
import json,os,resource,sys,time
from pathlib import Path
os.sched_setaffinity(0,{2})
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
assert int((cg/'cpu.weight').read_text())==int(os.environ['WEIGHT'])
assert os.getpriority(os.PRIO_PROCESS,0)==int(os.environ['NICE'])
print('ready',flush=True);start=float(sys.stdin.readline())
while time.monotonic()<start:pass
before=resource.getrusage(resource.RUSAGE_SELF);blocks=0;x=1
while time.monotonic()<start+4:
 for _ in range(5000):x=(1664525*x+1013904223)&0xffffffff
 blocks+=1
after=resource.getrusage(resource.RUSAGE_SELF)
print(json.dumps(dict(cgroup=str(cg),blocks=blocks,checksum=x,cpu_seconds=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)))
'''
BG=r'''
import json,subprocess,sys
ps=[subprocess.Popen([sys.executable,'-B','-c',sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
for p in ps:assert p.stdout.readline().strip()=='ready'
print('ready',flush=True);start=sys.stdin.readline()
for p in ps:p.stdin.write(start);p.stdin.flush();p.stdin.close()
rows=[]
for p in ps:
 rows.append(json.loads(p.stdout.readline()));p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
print(json.dumps(rows))
'''
PRODUCER=r'''
import json,os,sys,time
os.sched_setaffinity(0,{1})
start=float(sys.argv[1])
for i in range(80):
 target=start+i*.05
 while time.monotonic()<target:pass
 print(json.dumps(dict(index=i,target=target,sent=time.monotonic())),flush=True)
'''
def command(weight,nice,code,extra=()):
    return ['systemd-run','--user','--scope','-p',f'CPUWeight={weight}','-p','MemoryMax=128M','-p','TasksMax=16',
            '--','/usr/bin/env',f'WEIGHT={weight}',f'NICE={nice}','/usr/bin/nice','-n',str(nice),sys.executable,'-B','-c',code,*extra]
rows=[]
for weight,nice in [(100,0),(20,10),(20,10),(100,0)]:
    read_fd,write_fd=os.pipe()
    fg=subprocess.Popen(command(100,0,FG),stdin=read_fd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    os.close(read_fd)
    bg=subprocess.Popen(command(weight,nice,BG,[WORKER]),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    assert fg.stdout.readline().strip()=='ready'
    assert bg.stdout.readline().strip()=='ready'
    start=time.monotonic()+.3
    bg.stdin.write(str(start)+'\n');bg.stdin.flush();bg.stdin.close()
    producer=subprocess.Popen([sys.executable,'-B','-c',PRODUCER,str(start)],stdout=write_fd,stderr=subprocess.PIPE,text=True)
    os.close(write_fd)
    foreground=json.loads(fg.stdout.readline());background=json.loads(bg.stdout.readline())
    for p in (producer,fg,bg):p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
    assert len(foreground['requests'])==80
    for i,r in enumerate(foreground['requests']):
        assert r['index']==i
        data=str(i).encode()
        for _ in range(1000):data=hashlib.sha256(data).digest()
        assert data.hex()==r['sha256']
    rows.append(dict(background_weight=weight,background_nice=nice,foreground=foreground,background=background))
print(json.dumps(rows))
