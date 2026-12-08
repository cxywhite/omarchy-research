"""Observe an executor subprocess inheriting a synthetic model service budget."""
import json
import os
from pathlib import Path
import subprocess
import sys

cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
assert (cg/'cpu.weight').read_text().strip()=='20'
assert int((cg/'memory.max').read_text())==256*1024*1024
assert os.getpriority(os.PRIO_PROCESS,0)==10
before=(cg/'cpu.stat').read_text()
code=r'''
import hashlib,json,os,resource,time
from pathlib import Path
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
before=(cg/'memory.events.local').read_text()
data=b'synthetic-system-task'
for _ in range(250000):data=hashlib.sha256(data).digest()
blocks=[bytearray(4*1024*1024) for _ in range(16)]
for i,b in enumerate(blocks):b[0]=i+1;b[-1]=100+i
r=resource.getrusage(resource.RUSAGE_SELF)
print(json.dumps(dict(pid=os.getpid(),ppid=os.getppid(),cgroup=str(cg),weight=int((cg/'cpu.weight').read_text()),
                     nice=os.getpriority(os.PRIO_PROCESS,0),memory_high=int((cg/'memory.high').read_text()),
                     sha256=data.hex(),iterations=250000,checksum=sum(b[0]+b[-1] for b in blocks),
                     cpu_seconds=r.ru_utime+r.ru_stime,memory_events_before=before,
                     memory_events_after=(cg/'memory.events.local').read_text())))
'''
child=subprocess.run([sys.executable,'-B','-c',code],capture_output=True,text=True,timeout=25)
assert child.returncode==0,child.stderr
result=json.loads(child.stdout)
assert result['cgroup']==str(cg) and result['ppid']==os.getpid() and result['checksum']==1856
assert result['weight']==20 and result['nice']==10
print(json.dumps(dict(service_pid=os.getpid(),service_cgroup=str(cg),cpu_stat_before=before,
                      cpu_stat_after=(cg/'cpu.stat').read_text(),child=result)))
