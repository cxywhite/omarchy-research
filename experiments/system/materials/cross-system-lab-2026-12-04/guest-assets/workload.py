"""Identical bounded workloads for direct Python and served AgentOS runs."""
import hashlib
import json
import os
import pathlib
import resource
import time
import uuid

def execute(request):
    kind = request.get("kind", "cpu")
    started, cpu = time.perf_counter(), time.process_time()
    result = {"kind": kind}
    if kind == "cpu":
        iterations = int(request.get("iterations", 250000))
        if not 1 <= iterations <= 1000000:
            raise ValueError("Bounded fixture requires 1..1000000 iterations")
        value = b"cross-system-baseline"
        for _ in range(iterations):
            value = hashlib.sha256(value).digest()
        result.update(iterations=iterations, digest=value.hex())
    elif kind == "memory":
        size = int(request.get("mib", 16))
        if not 1 <= size <= 32:
            raise ValueError("Bounded fixture requires 1..32 MiB")
        block = bytearray(size * 1024 * 1024)
        for offset in range(0, len(block), 4096):
            block[offset] = 17
        result.update(mib=size, touched_pages=len(block)//4096, checksum=sum(block))
    elif kind == "file":
        directory = pathlib.Path.cwd() / "file-fixtures"
        directory.mkdir(exist_ok=True)
        path = directory / ("payload-" + uuid.uuid4().hex + ".bin")
        data = hashlib.sha256(b"fixed-file-fixture").digest() * 32768
        with path.open("xb") as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        readback = path.read_bytes()
        result.update(bytes=len(data), digest=hashlib.sha256(readback).hexdigest(), verified=readback == data)
    elif kind == "sleep":
        duration = float(request.get("seconds", 0.1))
        if not 0 <= duration <= 0.5:
            raise ValueError("Bounded sleep")
        time.sleep(duration)
        result["seconds"] = duration
    elif kind == "inspect":
        relative = pathlib.Path("/proc/self/cgroup").read_text().strip().split(":", 2)[2]
        group = pathlib.Path("/sys/fs/cgroup") / relative.lstrip("/")
        result.update(cgroup=relative, nice=os.getpriority(os.PRIO_PROCESS, 0), affinity=sorted(os.sched_getaffinity(0)))
        result["controls"] = {name:(group/name).read_text().strip() for name in ("cpu.max","cpu.weight","memory.max","memory.current","pids.max","pids.current") if (group/name).exists()}
    else:
        raise ValueError("Unknown test kind")
    result.update(cpu_seconds=time.process_time()-cpu, wall_seconds=time.perf_counter()-started, max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return result

if __name__ == "__main__":
    import sys
    print(json.dumps(execute(json.loads(sys.argv[1]))))
