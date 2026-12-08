"""Touch and verify one byte in every 4 KiB page of a bounded 64 MiB working set."""
import json
import os
from pathlib import Path
import time

cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
high=int((cg/'memory.high').read_text())
maximum=int((cg/'memory.max').read_text())
assert high==int(os.environ['PROBE_HIGH_MIB'])*1024*1024
assert high in (48*1024*1024,256*1024*1024) and maximum==256*1024*1024
assert '/user.slice/' in str(cg) and 'scope' in str(cg)
available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
assert available>3*1024*1024
def sample():
    return dict(events={k:int(v) for k,v in (x.split() for x in (cg/'memory.events.local').read_text().splitlines())},
                psi={x.split()[0]:int(x.rsplit('total=',1)[1]) for x in (cg/'memory.pressure').read_text().splitlines()},
                current=int((cg/'memory.current').read_text()),swap=int((cg/'memory.swap.current').read_text()))
before=sample();start=time.monotonic();blocks=[]
for i in range(16):
    block=bytearray(4*1024*1024)
    for j in range(1024):block[j*4096]=(i+j)%251
    blocks.append(block)
    assert time.monotonic()-start<20
actual=sum(block[j*4096] for block in blocks for j in range(1024))
expected=sum((i+j)%251 for i in range(16) for j in range(1024))
after=sample()
print(json.dumps(dict(cgroup=str(cg),memory_high=high,memory_max=maximum,bytes_allocated=67108864,
                      pages_written_and_verified=16384,page_stride=4096,checksum=actual,expected_checksum=expected,
                      seconds=time.monotonic()-start,available_kib=available,before=before,after=after)))
assert actual==expected
assert after['events']['oom']==before['events']['oom']
