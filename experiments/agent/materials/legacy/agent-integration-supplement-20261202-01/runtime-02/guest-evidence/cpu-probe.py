import os,time,pathlib,json,hashlib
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
