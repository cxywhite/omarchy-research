"""Bounded per-process wait-path diagnosis; no machine clock changes."""
import ctypes
import json
import math
import os
from pathlib import Path
import select
import time

os.sched_setaffinity(0,{2})
libc=ctypes.CDLL(None,use_errno=True)
class Timespec(ctypes.Structure):
    _fields_=[('sec',ctypes.c_long),('nsec',ctypes.c_long)]
libc.clock_nanosleep.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.POINTER(Timespec),ctypes.c_void_p]
libc.prctl.argtypes=[ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong]
default_slack=int(Path('/proc/self/timerslack_ns').read_text())
cg=Path('/proc/self/cgroup').read_text().strip()
rows=[]
# Balanced API ordering; every block has 30 requests on a fixed absolute schedule.
for slack,modes in [(default_slack,('sleep','select','native')), (1,('native','select','sleep')),
                    (1,('sleep','select','native')), (default_slack,('native','select','sleep'))]:
    assert libc.prctl(29,slack,0,0,0)==0,ctypes.get_errno()
    assert int(Path('/proc/self/timerslack_ns').read_text())==slack
    for mode in modes:
        start=time.monotonic()+.05
        before_sched=list(map(int,Path('/proc/self/schedstat').read_text().split()))
        before_cpu=time.process_time()
        before_raw=time.clock_gettime(time.CLOCK_MONOTONIC_RAW)
        before_wall=time.monotonic()
        lateness=[]
        for i in range(30):
            target=start+.05*i
            remaining=target-time.monotonic()
            if remaining>0:
                if mode=='sleep':time.sleep(remaining)
                elif mode=='select':select.select([],[],[],remaining)
                else:
                    ts=Timespec(int(target),int((target-int(target))*1e9))
                    result=libc.clock_nanosleep(1,1,ctypes.byref(ts),None)
                    assert result==0,result
            lateness.append(max(0,(time.monotonic()-target)*1000))
        after_sched=list(map(int,Path('/proc/self/schedstat').read_text().split()))
        ordered=sorted(lateness)
        rows.append(dict(mode=mode,slack_ns=slack,raw_lateness_ms=lateness,p95_ms=ordered[math.ceil(.95*len(ordered))-1],
                         cpu_seconds=time.process_time()-before_cpu,wall_seconds=time.monotonic()-before_wall,
                         raw_clock_seconds=time.clock_gettime(time.CLOCK_MONOTONIC_RAW)-before_raw,
                         schedstat_delta=[b-a for a,b in zip(before_sched,after_sched)]))
assert libc.prctl(29,default_slack,0,0,0)==0
print(json.dumps(dict(default_slack_ns=default_slack,affinity=sorted(os.sched_getaffinity(0)),cgroup=cg,rows=rows)))
