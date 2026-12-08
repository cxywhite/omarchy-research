import sys,fcntl
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
p,env=case('os-resource-cow')
probe=r"""import os,time,pathlib,json,hashlib
cgrel=pathlib.Path('/proc/self/cgroup').read_text().strip().split('::',1)[1]
cgroup=pathlib.Path('/sys/fs/cgroup'+cgrel)
def current():
    return {n:(cgroup/n).read_text().strip() for n in ['cpu.max','cpu.stat','memory.max','memory.current','pids.max','pids.current'] if (cgroup/n).exists()}
allocation=bytearray(16*1024*1024)
for n in range(0,len(allocation),4096):allocation[n]=1
before=current();start=time.monotonic();cpu=time.process_time();count=0;data=b'x'*65536
while time.monotonic()-start<6:
    hashlib.sha256(data).digest();count+=1
elapsed=time.monotonic()-start;cpu_elapsed=time.process_time()-cpu
print(json.dumps({'pid':os.getpid(),'cgroup':cgrel,'before':before,'after':current(),'wall_seconds':elapsed,'cpu_seconds':cpu_elapsed,'cpu_ratio':cpu_elapsed/elapsed,'iterations':count,'memory_allocation_bytes':len(allocation)}))
"""
write(ROOT/'cpu-probe.py',probe)
results=[]
for quota,trial in [(100,1),(50,1),(50,2),(100,2)]:
    unit='omarchy-lab-r02-cpu-'+str(quota)+'-'+str(trial)
    state=run(unit+'-preflight',['systemctl','--user','show',unit+'.scope','-p','LoadState'],env,p/'work')
    assert 'LoadState=not-found' in state['stdout']
    args=['systemd-run','--user','--scope','--unit='+unit,'-p','CPUQuota='+str(quota)+'%','-p','MemoryMax=128M','-p','TasksMax=16','/usr/bin/python3','-B',str(ROOT/'cpu-probe.py')]
    outcome=run(unit,args,env,p/'work',timeout=20)
    row={'quota_percent':quota,'trial':trial,'exit_code':outcome['exit_code']}
    if outcome['exit_code']==0:
        row.update(json.loads(outcome['stdout'].strip().splitlines()[-1]))
    results.append(row)
write(ROOT/'evidence/cpu-quota-results.json',json.dumps(results,indent=2));print('CPU_QUOTA_RESULTS',json.dumps(results))
source=p/'work/cow-source.bin';clone=p/'work/cow-clone.bin'
write(source,os.urandom(8*1024*1024))
with source.open('rb') as f:os.fsync(f.fileno())
original=hashlib.sha256(source.read_bytes()).hexdigest()
reflink=run('btrfs-reflink',['cp','--reflink=always','--no-clobber','--',str(source),str(clone)],env,p/'work')
if reflink['exit_code']==0:
    assert clone.read_bytes()==source.read_bytes()
    before=run('btrfs-extents-before',['filefrag','-v',str(source),str(clone)],env,p/'work')
    with clone.open('r+b') as f:
        old=f.read(16);f.seek(0);f.write(bytes(x^0x55 for x in old));f.flush();os.fsync(f.fileno())
    after=run('btrfs-extents-after',['filefrag','-v',str(source),str(clone)],env,p/'work')
    item={'bytes':source.stat().st_size,'reflink_exit':reflink['exit_code'],'source_sha256_before':original,'source_sha256_after':hashlib.sha256(source.read_bytes()).hexdigest(),'clone_sha256_after':hashlib.sha256(clone.read_bytes()).hexdigest(),'only_clone_prefix_changed':source.read_bytes()[16:]==clone.read_bytes()[16:],'shared_extent_before':'shared' in before['stdout'],'shared_extent_after':'shared' in after['stdout']}
    write(ROOT/'evidence/btrfs-cow-result.json',json.dumps(item,indent=2));print('COW_RESULT',json.dumps(item))
runtime={}
for f in pathlib.Path('/proc/sys/kernel').glob('sched*bore*'):
    if f.is_file():
        try:runtime[str(f)]=f.read_text().strip()
        except PermissionError:pass
for block in pathlib.Path('/sys/block').iterdir():
    scheduler=block/'queue/scheduler'
    if scheduler.is_file() and not block.name.startswith(('loop','ram','zram')):runtime[str(scheduler)]=scheduler.read_text().strip()
print('SCHEDULER_RUNTIME',json.dumps(runtime));write(ROOT/'evidence/scheduler-runtime.json',json.dumps(runtime,indent=2))
