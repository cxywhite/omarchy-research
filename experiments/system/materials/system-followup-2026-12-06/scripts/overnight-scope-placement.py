"""Observe benign process placement under user/system managers; no package actions."""
import json
import os
from pathlib import Path
import subprocess
import sys

probe=r'''
import json,os
from pathlib import Path
cg=Path('/proc/self/cgroup').read_text().strip().split('::',1)[1]
path=Path('/sys/fs/cgroup')/cg.lstrip('/')
maximum=(path/'memory.max').read_text().strip();tasks=(path/'pids.max').read_text().strip()
assert maximum==str(64*1024*1024) and tasks=='16'
print(json.dumps(dict(pid=os.getpid(),uid=os.getuid(),cgroup=cg,memory_max=maximum,pids_max=tasks)))
'''
rows=[]
for repeat in (1,2,3):
    order=('user','system') if repeat!=2 else ('system','user')
    for mode in order:
        command=(['systemd-run','--user'] if mode=='user' else ['sudo','-n','systemd-run'])
        command+=['--scope','--quiet','--collect','-p','MemoryMax=64M','-p','TasksMax=16','--',sys.executable,'-B','-c',probe]
        r=subprocess.run(command,capture_output=True,text=True,timeout=10)
        assert r.returncode==0,(mode,r.stderr)
        result=json.loads(r.stdout)
        if mode=='user':assert result['cgroup'].startswith('/user.slice/') and '/app.slice/' in result['cgroup']
        else:assert result['cgroup'].startswith('/system.slice/') and '/user.slice/' not in result['cgroup']
        rows.append(dict(mode=mode,repeat=repeat,exit_code=r.returncode,process=result,stderr=r.stderr))
print(json.dumps(rows))
