"""Bounded, repeatable system probes. All file fixtures are new and retained."""
import argparse
import ctypes
import hashlib
import json
import mmap
import os
import pathlib
import platform
import random
import resource
import statistics
import subprocess
import sys
import threading
import time

MIB = 1024 * 1024
VOLUME = pathlib.Path('/mnt/cross-system-volume')
CHUNK = hashlib.sha256(b'cross-system-cpu-v1').digest() * 32768

def command(args):
    r = subprocess.run(args, capture_output=True, text=True, timeout=30)
    if r.returncode:
        raise RuntimeError({'args': args, 'code': r.returncode, 'stderr': r.stderr})
    return r.stdout.strip()

def read(path):
    p = pathlib.Path(path)
    return p.read_text().strip() if p.exists() else None

def clock_work():
    w, c, raw = time.perf_counter(), time.process_time(), time.clock_gettime(time.CLOCK_MONOTONIC_RAW)
    digest = None
    for _ in range(128):
        digest = hashlib.sha256(CHUNK).hexdigest()
    return dict(wall_s=time.perf_counter()-w, cpu_s=time.process_time()-c,
                raw_s=time.clock_gettime(time.CLOCK_MONOTONIC_RAW)-raw, mib=128, digest=digest)

def cpu_work():
    w, c = time.perf_counter(), time.process_time()
    for _ in range(512):
        digest = hashlib.sha256(CHUNK).hexdigest()
    elapsed = time.perf_counter()-w
    return dict(mib=512, wall_s=elapsed, cpu_s=time.process_time()-c,
                mib_s=512/elapsed, digest=digest)

def fork_result(function, cpu):
    rfd, wfd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(rfd)
        try:
            os.sched_setaffinity(0, {cpu})
            payload = json.dumps(function()).encode()
            os.write(wfd, payload)
            os._exit(0)
        except BaseException as error:
            os.write(wfd, json.dumps({'error': repr(error)}).encode())
            os._exit(1)
    os.close(wfd)
    return pid, rfd

def receive(child):
    pid, fd = child
    data = bytearray()
    while True:
        part = os.read(fd, 65536)
        if not part:
            break
        data.extend(part)
    os.close(fd)
    _, status = os.waitpid(pid, 0)
    result = json.loads(data)
    if status != 0:
        raise RuntimeError(result)
    return result

def cpu_parallel():
    w = time.perf_counter()
    children = [fork_result(cpu_work, cpu) for cpu in [2,3,4,5]]
    values = [receive(child) for child in children]
    elapsed = time.perf_counter()-w
    assert len({v['digest'] for v in values}) == 1
    return dict(workers=4, mib=2048, wall_s=elapsed, mib_s=2048/elapsed, workers_data=values)

def memory_work():
    size = 64*MIB
    before = resource.getrusage(resource.RUSAGE_SELF)
    w = time.perf_counter()
    block = mmap.mmap(-1, size)
    for i in range(0, size, 4096):
        block[i] = 29
    fault_s = time.perf_counter()-w
    after = resource.getrusage(resource.RUSAGE_SELF)
    destination = mmap.mmap(-1, size)
    source_address = ctypes.addressof(ctypes.c_char.from_buffer(block))
    destination_address = ctypes.addressof(ctypes.c_char.from_buffer(destination))
    ctypes.memmove(destination_address, source_address, size)
    w = time.perf_counter()
    for _ in range(16):
        ctypes.memmove(destination_address, source_address, size)
    copy_s = time.perf_counter()-w
    verified = all(destination[i] == 29 for i in range(0,size,4096))
    block.close()
    destination.close()
    return dict(allocated_mib=64, fault_wall_s=fault_s,
                minor_faults=after.ru_minflt-before.ru_minflt,
                major_faults=after.ru_majflt-before.ru_majflt,
                copy_mib=1024, copy_wall_s=copy_s, copy_mib_s=1024/copy_s, verified=verified)

def process_work():
    w = time.perf_counter()
    for _ in range(64):
        pid = os.fork()
        if pid == 0:
            os._exit(0)
        assert os.waitpid(pid,0)[1] == 0
    fork_s = time.perf_counter()-w
    w = time.perf_counter()
    for _ in range(128):
        thread = threading.Thread(target=lambda: None)
        thread.start()
        thread.join()
    return dict(forks=64, fork_wait_s=fork_s, fork_wait_us=fork_s/64*1e6,
                threads=128, thread_start_join_s=time.perf_counter()-w)

def pipe_work():
    parent_read, child_write = os.pipe()
    child_read, parent_write = os.pipe()
    rounds = 4000
    pid = os.fork()
    if pid == 0:
        os.close(parent_read)
        os.close(parent_write)
        for _ in range(rounds):
            if os.read(child_read,1) != b'x':
                os._exit(2)
            os.write(child_write,b'x')
        os._exit(0)
    os.close(child_read)
    os.close(child_write)
    w = time.perf_counter()
    for _ in range(rounds):
        os.write(parent_write,b'x')
        assert os.read(parent_read,1) == b'x'
    elapsed = time.perf_counter()-w
    assert os.waitpid(pid,0)[1] == 0
    os.close(parent_read)
    os.close(parent_write)
    return dict(round_trips=rounds, wall_s=elapsed, round_trip_us=elapsed/rounds*1e6)

def scheduler_work():
    # All competing tasks share CPU 2 and one cgroup at identical nice level.
    stop = mmap.mmap(-1,4096)
    stop[0] = 0
    def hog():
        iterations = 0
        cpu_start = time.process_time()
        hard_deadline = time.perf_counter()+20
        while stop[0] == 0 and time.perf_counter()<hard_deadline:
            hashlib.sha256(CHUNK).digest()
            iterations += 1
        return dict(mib=iterations,cpu_s=time.process_time()-cpu_start)
    children = [fork_result(hog,2) for _ in range(4)]
    latencies = []
    start = time.perf_counter()
    time.sleep(.2)
    try:
        for _ in range(400):
            t = time.perf_counter()
            time.sleep(.002)
            latencies.append(max(0,(time.perf_counter()-t-.002)*1000))
            hashlib.sha256(CHUNK[:32768]).digest()
            if time.perf_counter()-start>15:
                break
    finally:
        stop[0] = 1
    elapsed = time.perf_counter()-start
    background = [receive(child) for child in children]
    stop.close()
    ordered = sorted(latencies)
    def percentile(q):
        return ordered[min(len(ordered)-1,int((len(ordered)-1)*q))]
    return dict(method='shared-byte-stop-no-worker-lock',samples=len(latencies), sleep_ms=2, competitors=4, wall_s=elapsed,
                median_ms=statistics.median(latencies), p95_ms=percentile(.95), p99_ms=percentile(.99),
                maximum_ms=max(latencies), over_5ms=sum(x>5 for x in latencies),
                wake_lateness_ms=latencies, background=background)

def filesystem_work(directory):
    directory.mkdir()
    data = random.Random(20261204).randbytes(8*MIB)
    path = directory/'sequential.bin'
    w = time.perf_counter()
    with path.open('xb',buffering=0) as output:
        for offset in range(0,len(data),65536):
            assert output.write(data[offset:offset+65536]) == 65536
        os.fsync(output.fileno())
    write_s = time.perf_counter()-w
    expected = hashlib.sha256(data).hexdigest()
    # Direct reads bypass the guest page cache; host caching is recorded separately.
    fd = os.open(path,os.O_RDONLY|os.O_DIRECT)
    aligned = mmap.mmap(-1,65536)
    result = hashlib.sha256()
    w = time.perf_counter()
    read_bytes = 0
    try:
        for _ in range(128):
            n = os.readv(fd,[aligned])
            assert n == 65536
            read_bytes += n
            result.update(aligned)
    finally:
        os.close(fd)
        aligned.close()
    read_s = time.perf_counter()-w
    w = time.perf_counter()
    for i in range(64):
        with (directory/('entry-%03d.bin'%i)).open('xb',buffering=0) as output:
            output.write(data[i*4096:(i+1)*4096])
            os.fsync(output.fileno())
    dfd = os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
    os.fsync(dfd)
    os.close(dfd)
    metadata_s = time.perf_counter()-w
    assert expected == result.hexdigest()
    return dict(bytes=len(data), write_fsync_s=write_s, write_mib_s=8/write_s,
                direct_read_bytes=read_bytes, direct_read_s=read_s, direct_read_mib_s=8/read_s,
                metadata_files=64, metadata_create_fsync_s=metadata_s, verified=True,digest=expected)

def snapshot_work(directory):
    live = directory/'live'
    snapshot = directory/'snapshot'
    command(['btrfs','subvolume','create',str(live)])
    data = random.Random(20261204).randbytes(65536)*64
    with (live/'payload.bin').open('xb') as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
    w = time.perf_counter()
    command(['btrfs','subvolume','snapshot','-r',str(live),str(snapshot)])
    elapsed = time.perf_counter()-w
    with (live/'payload.bin').open('ab') as output:
        output.write(b'new-content\n')
        output.flush()
        os.fsync(output.fileno())
    expected = hashlib.sha256(data).hexdigest()
    verified = hashlib.sha256((snapshot/'payload.bin').read_bytes()).hexdigest() == expected
    assert verified and (live/'payload.bin').stat().st_size>len(data)
    return dict(payload_bytes=len(data),snapshot_wall_s=elapsed,retained_original=verified,
                snapshot_readonly=command(['btrfs','property','get','-ts',str(snapshot),'ro']))

def environment():
    group = read('/proc/self/cgroup').split(':',2)[2]
    cg = pathlib.Path('/sys/fs/cgroup')/group.lstrip('/')
    return dict(kernel=platform.release(),python=platform.python_version(),libc=platform.libc_ver(),
        affinity=sorted(os.sched_getaffinity(0)), cpu_count=os.cpu_count(),nice=os.getpriority(os.PRIO_PROCESS,0),
        memory=read('/proc/meminfo'),pressure={k:read('/proc/pressure/'+k) for k in ['cpu','memory','io']},
        controls={k:read(cg/k) for k in ['cpu.max','cpuset.cpus.effective','memory.max','memory.swap.max','memory.events']},
        settings={k:read('/proc/sys/'+k) for k in ['kernel/sched_bore','kernel/sched_autogroup_enabled','vm/swappiness','vm/vfs_cache_pressure']},
        volume=command(['findmnt','-J',str(VOLUME)]), block_scheduler=read('/sys/block/sdb/queue/scheduler'),
        btrfs=command(['btrfs','version']),sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest())

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--label',required=True)
    p.add_argument('--mode',choices=['full','scheduler','clock','cpu'],default='full')
    p.add_argument('--repetitions',type=int,default=5)
    p.add_argument('--bore',type=int,choices=[0,1])
    a = p.parse_args()
    assert a.label.replace('-','').isalnum() and 1<=a.repetitions<=7
    os.sched_setaffinity(0,{2})
    bore = pathlib.Path('/proc/sys/kernel/sched_bore')
    original = bore.read_text() if a.bore is not None else None
    base = VOLUME/'cross-system-fixtures'
    base.mkdir(exist_ok=True)
    target = base/a.label
    target.mkdir()
    if a.mode=='full' and os.statvfs(VOLUME).f_bavail*os.statvfs(VOLUME).f_frsize < 180*MIB:
        raise RuntimeError('Insufficient retained-fixture space; preserve data and stop.')
    records=[]
    try:
        if a.bore is not None:
            bore.write_text(str(a.bore)+'\n')
            assert int(bore.read_text())==a.bore
        before = environment()
        for index in range(a.repetitions+1):
            item = dict(index=index,warmup=index==0)
            if a.mode=='full':
                for name,fn in [('cpu',cpu_work),('cpu_parallel',cpu_parallel),('memory',memory_work),('process',process_work),('pipe',pipe_work),('scheduler',scheduler_work)]:
                    item[name]=fn()
                directory=target/('sample-%02d'%index)
                item['filesystem']=filesystem_work(directory)
                item['snapshot']=snapshot_work(directory)
            elif a.mode=='scheduler':
                item['scheduler']=scheduler_work()
            elif a.mode=='cpu':
                item['cpu']=cpu_work()
            else:
                item['clock']=clock_work()
            records.append(item)
        after = environment()
    finally:
        if original is not None:
            bore.write_text(original)
            assert bore.read_text()==original
    print(json.dumps(dict(label=a.label,mode=a.mode,before=before,samples=records,after=after,
                          bore_restored=original is None or bore.read_text()==original),separators=(',',':')))

if __name__=='__main__':
    main()
