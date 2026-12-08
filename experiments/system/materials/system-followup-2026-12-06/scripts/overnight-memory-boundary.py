"""One pre-registered working-set/cgroup-high case; only anonymous test memory."""
import json
import os
from pathlib import Path
import signal
import time

work=int(os.environ['WORK_MIB']);high=int(os.environ['HIGH_MIB'])
assert work in (16,32,48,64) and high in (48,96)
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
assert int((cg/'memory.high').read_text())==high*2**20
assert int((cg/'memory.max').read_text())==256*2**20
assert int((cg/'pids.max').read_text())==32
available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
assert available>3*1024*1024
def snapshot():
    return dict(events={k:int(v) for k,v in (x.split() for x in (cg/'memory.events.local').read_text().splitlines())},
                psi={x.split()[0]:int(x.rsplit('total=',1)[1]) for x in (cg/'memory.pressure').read_text().splitlines()},
                current=int((cg/'memory.current').read_text()),peak=int((cg/'memory.peak').read_text()),
                swap=int((cg/'memory.swap.current').read_text()))
def overdue(signum,frame):raise RuntimeError('40-second fixture deadline reached')
signal.signal(signal.SIGALRM,overdue);signal.alarm(40)
start=time.monotonic();before=snapshot();blocks=[];error=None;checksum=None;expected=None
try:
    for i in range(work//4):
        b=bytearray(4*2**20)
        for j in range(1024):b[j*4096]=(i+j)%251
        blocks.append(b)
        assert time.monotonic()-start<30,'Allocation phase exceeded 30 seconds'
    checksum=sum(b[j*4096] for b in blocks for j in range(1024))
    expected=sum((i+j)%251 for i in range(work//4) for j in range(1024))
    assert checksum==expected
except Exception as exc:
    error=repr(exc)
finally:
    signal.alarm(0)
after=snapshot()
print(json.dumps(dict(work_mib=work,high_mib=high,cgroup=str(cg),available_kib=available,
                      elapsed_seconds=time.monotonic()-start,pages_verified=len(blocks)*1024 if error is None else None,
                      checksum=checksum,expected_checksum=expected,before=before,after=after,error=error)))
assert error is None,error
assert after['events']['oom']==before['events']['oom']
