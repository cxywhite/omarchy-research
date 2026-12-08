"""One 64 MiB cgroup memory-high diagnostic, bounded and self-reporting."""
import json
import os
from pathlib import Path
import time

cg = Path('/sys/fs/cgroup') / Path('/proc/self/cgroup').read_text().strip().split('::', 1)[1].lstrip('/')
high = int((cg/'memory.high').read_text())
maximum = int((cg/'memory.max').read_text())
expected_high = int(os.environ.get('PROBE_HIGH_MIB', '48'))*1024*1024
assert high == expected_high and high in (48*1024*1024,256*1024*1024), (cg, high)
assert 64*1024*1024 < maximum <= 256*1024*1024, maximum
assert '/user.slice/' in str(cg) and 'scope' in str(cg), cg
available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
                     if line.startswith('MemAvailable:')))
assert available > 3*1024*1024, available

def events():
    return {k:int(v) for k,v in (line.split() for line in (cg/'memory.events.local').read_text().splitlines())}

def pressure():
    return {line.split()[0]:int(line.rsplit('total=',1)[1])
            for line in (cg/'memory.pressure').read_text().splitlines()}

before_events, before_psi = events(), pressure()
start = time.monotonic()
blocks = []
for i in range(16):
    b = bytearray(4*1024*1024)
    b[0] = i+1
    b[-1] = 100+i
    blocks.append(b)
checksum = sum(b[0]+b[-1] for b in blocks)
after_events, after_psi = events(), pressure()
print(json.dumps(dict(pid=os.getpid(), cgroup=str(cg), memory_high=high, memory_max=maximum,
                      available_kib=available, bytes_allocated=sum(map(len,blocks)),
                      checksum=checksum, seconds=time.monotonic()-start,
                      memory_current=int((cg/'memory.current').read_text()),
                      events_before=before_events, events_after=after_events,
                      psi_before=before_psi, psi_after=after_psi)))
assert checksum == sum((i+1)+(100+i) for i in range(16))
assert after_events['oom'] == before_events['oom']
