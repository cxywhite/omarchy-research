"""Policy experiments on retained file fixtures and a new private mapping only."""
import argparse
import hashlib
import json
import mmap
import os
import pathlib
import random
import resource
import runpy
import subprocess
import sys
import time
COMMON=runpy.run_path('/opt/cross-system-assets/system-bench.py')
command=COMMON['command']
read=COMMON['read']
MIB=1024*1024

def compression(directory,index):
    rng=random.Random(20261204)
    lines=[]
    for i in range(24000):
        lines.append(json.dumps({'record':i,'category':'desktop-state','action':'window-focus','state':'ready','payload':rng.choice(['editor','terminal','browser','files']),'group':i%32},separators=(',',':'))+'\n')
    seed=''.join(lines).encode()
    data=(seed*2)[:4*MIB]
    digest=hashlib.sha256(data).hexdigest()
    order=[1,3] if index%2==0 else [3,1]
    results=[]
    for level in order:
        path=directory/('zstd-%d.bin'%level)
        with path.open('xb'):
            pass
        command(['btrfs','property','set',str(path),'compression','zstd:'+str(level)])
        property_value=command(['btrfs','property','get',str(path),'compression'])
        started,cpu=time.perf_counter(),time.process_time()
        with path.open('ab',buffering=0) as output:
            for offset in range(0,len(data),65536):
                output.write(data[offset:offset+65536])
            os.fsync(output.fileno())
        write_s=time.perf_counter()-started
        cpu_s=time.process_time()-cpu
        info=path.stat()
        with path.open('rb',buffering=0) as source:
            os.posix_fadvise(source.fileno(),0,0,os.POSIX_FADV_DONTNEED)
            started=time.perf_counter()
            content=source.read()
            read_s=time.perf_counter()-started
        assert hashlib.sha256(content).hexdigest()==digest
        results.append(dict(level=level,property=property_value,logical_bytes=len(data),allocated_bytes=info.st_blocks*512,
                            write_fsync_s=write_s,user_cpu_s=cpu_s,read_after_file_cache_hint_s=read_s,verified=True,digest=digest))
    return results

def swap_status():
    fields={line.split(':',1)[0]:line.split(':',1)[1].strip() for line in pathlib.Path('/proc/self/status').read_text().splitlines() if ':' in line}
    cg=pathlib.Path('/sys/fs/cgroup')/read('/proc/self/cgroup').split(':',2)[2].lstrip('/')
    return dict(vm_swap_kib=int(fields.get('VmSwap','0 kB').split()[0]),
                cgroup_swap=read(cg/'memory.swap.current'),zram_mm_stat=read('/sys/block/zram0/mm_stat'))

def pageout():
    size=128*MIB
    pattern=random.Random(20261204).randbytes(32768)*2
    before=swap_status()
    block=mmap.mmap(-1,size,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS)
    for _ in range(size//len(pattern)):
        block.write(pattern)
    resident=swap_status()
    started=time.perf_counter()
    # Verified against the running guests' Linux UAPI header; Python's build
    # headers predate these symbolic exports, but madvise accepts the ABI values.
    block.madvise(getattr(mmap,'MADV_COLD',20))
    block.madvise(getattr(mmap,'MADV_PAGEOUT',21))
    advisory_s=time.perf_counter()-started
    time.sleep(2)
    out=swap_status()
    r0=resource.getrusage(resource.RUSAGE_SELF)
    started=time.perf_counter()
    checksum=sum(block[offset] for offset in range(0,size,4096))
    elapsed=time.perf_counter()-started
    r1=resource.getrusage(resource.RUSAGE_SELF)
    expected=sum(pattern[offset%len(pattern)] for offset in range(0,size,4096))
    assert checksum==expected
    back=swap_status()
    block.close()
    return dict(mib=128,advisory_s=advisory_s,settle_s=2,page_in_s=elapsed,
                major_faults=r1.ru_majflt-r0.ru_majflt,minor_faults=r1.ru_minflt-r0.ru_minflt,
                before=before,resident=resident,after_pageout=out,after_read=back,
                pageout_kib=out['vm_swap_kib']-resident['vm_swap_kib'],verified=True,checksum=checksum)

def quota(label,index):
    order=[100,50] if index%2==0 else [50,100]
    results=[]
    code="import runpy,json,pathlib; m=runpy.run_path('/opt/cross-system-assets/system-bench.py'); r=m['cpu_work'](); c=pathlib.Path('/sys/fs/cgroup')/pathlib.Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/'); r['cpu_stat']=(c/'cpu.stat').read_text(); r['cpu_max']=(c/'cpu.max').read_text(); print(json.dumps(r))"
    for percent in order:
        result=command(['systemd-run','--quiet','--wait','--pipe','--unit='+label+'-q-'+str(index)+'-'+str(percent),
            '--slice=crossbench.slice','-p','AllowedCPUs=2','-p','CPUQuota='+str(percent)+'%',
            '-p','MemoryMax=768M','-p','MemorySwapMax=0','-p','TasksMax=64',
            '/usr/bin/env','/opt/cross-system-native311/bin/python3.11','-B','-c',code])
        results.append({'quota_percent':percent,**json.loads(result)})
    return results

def io_scheduler(directory,index):
    policy=pathlib.Path('/sys/block/sdb/queue/scheduler')
    available=policy.read_text()
    original=available.split('[',1)[1].split(']',1)[0]
    assert 'kyber' in available and 'mq-deadline' in available
    order=['kyber','mq-deadline'] if index%2==0 else ['mq-deadline','kyber']
    results=[]
    try:
        for selected in order:
            policy.write_text(selected+'\n')
            assert '['+selected+']' in policy.read_text()
            value=COMMON['filesystem_work'](directory/selected)
            results.append({'scheduler':selected,**value})
    finally:
        policy.write_text(original+'\n')
        assert '['+original+']' in policy.read_text()
    return {'initial':original,'results':results,'restored':True}

p=argparse.ArgumentParser()
p.add_argument('--label',required=True)
p.add_argument('--mode',choices=['compression','pageout','quota','ioscheduler'],required=True)
p.add_argument('--repetitions',type=int,default=5)
a=p.parse_args()
assert a.label.replace('-','').isalnum() and 1<=a.repetitions<=7
os.sched_setaffinity(0,{2})
target=pathlib.Path('/mnt/cross-system-volume/cross-system-fixtures')/a.label
target.mkdir()
before=COMMON['environment']()
samples=[]
for i in range(a.repetitions+1):
    directory=target/('sample-%02d'%i)
    directory.mkdir()
    if a.mode=='compression':
        value=compression(directory,i)
    elif a.mode=='pageout':
        value=pageout()
    elif a.mode=='ioscheduler':
        value=io_scheduler(directory,i)
    else:
        value=quota(a.label,i)
    samples.append({'index':i,'warmup':i==0,a.mode:value})
print(json.dumps(dict(label=a.label,mode=a.mode,before=before,samples=samples,after=COMMON['environment'](),
                      policy_sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()),separators=(',',':')))
