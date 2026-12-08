"""Observe real child and independent service scope memberships; no OOM."""
import json
import os
from pathlib import Path
import subprocess
import sys

def group(pid):
    raw=Path('/proc')/str(pid)/'cgroup'
    return raw.read_text().strip().split('::',1)[1]

def ppid(pid):
    status=(Path('/proc')/str(pid)/'status').read_text()
    return int(next(line.split()[1] for line in status.splitlines() if line.startswith('PPid:')))

code='import os,time;print(os.getpid(),flush=True);time.sleep(1)'
child=subprocess.Popen([sys.executable,'-c',code],stdout=subprocess.PIPE,text=True)
child_pid=int(child.stdout.readline().strip())
child_data=dict(pid=child_pid,ppid=ppid(child_pid),cgroup=group(child_pid))
child.wait(timeout=3)
assert child.returncode==0 and child_data['ppid']==os.getpid()
service=subprocess.Popen(['systemd-run','--user','--scope','-p','MemoryMax=256M','--',sys.executable,'-c',code],
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
service_pid=int(service.stdout.readline().strip())
service_data=dict(pid=service_pid,ppid=ppid(service_pid),cgroup=group(service_pid))
out,err=service.communicate(timeout=4)
assert service.returncode==0 and not out
assert service_data['cgroup']!=group(os.getpid())
print(json.dumps(dict(parent=dict(pid=os.getpid(),cgroup=group(os.getpid())),
                      child=child_data,service=service_data,stderr=err)))
