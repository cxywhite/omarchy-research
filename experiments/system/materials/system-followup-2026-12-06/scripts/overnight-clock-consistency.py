"""Compare syscall/vDSO clock readings with bounded sandwich samples and waits."""
import ctypes as C
import json
import os
from pathlib import Path
import platform
import re
import signal
import time

assert platform.machine()=='x86_64'
header=Path('/usr/include/asm/unistd_64.h').read_text()
number=int(re.search(r'#define __NR_clock_gettime (\d+)',header).group(1));assert number==228
lib=C.CDLL(None,use_errno=True);lib.syscall.restype=C.c_long
class Timespec(C.Structure):_fields_=[('seconds',C.c_long),('nanoseconds',C.c_long)]
lib.clock_nanosleep.argtypes=[C.c_int,C.c_int,C.POINTER(Timespec),C.c_void_p];lib.clock_nanosleep.restype=C.c_int
def kernel_clock(clock):
    ts=Timespec()
    result=lib.syscall(C.c_long(number),C.c_int(clock),C.byref(ts))
    assert result==0,C.get_errno()
    return ts.seconds*1000000000+ts.nanoseconds
def timeout(signum,frame):raise RuntimeError('30-second diagnosis deadline')
signal.signal(signal.SIGALRM,timeout);signal.alarm(30)
allowed=sorted(os.sched_getaffinity(0));samples=[]
for cpu in allowed:
    os.sched_setaffinity(0,{cpu})
    for clock in (time.CLOCK_MONOTONIC,time.CLOCK_MONOTONIC_RAW):
        for i in range(100):
            first=time.clock_gettime_ns(clock);middle=kernel_clock(clock);last=time.clock_gettime_ns(clock)
            samples.append(dict(cpu=cpu,clock=clock,index=i,fast_before_ns=first,kernel_ns=middle,fast_after_ns=last,
                                outside_ns=max(first-middle,middle-last,0),call_window_ns=last-first))
os.sched_setaffinity(0,{2});waits=[]
for i in range(20):
    origin='kernel' if i%2 else 'fast'
    before=time.monotonic_ns();kernel_before=kernel_clock(time.CLOCK_MONOTONIC)
    reference=kernel_before if origin=='kernel' else before;target=reference+50000000
    ts=Timespec(target//1000000000,target%1000000000)
    code=lib.clock_nanosleep(time.CLOCK_MONOTONIC,1,C.byref(ts),None)
    after=time.monotonic_ns();kernel_after=kernel_clock(time.CLOCK_MONOTONIC)
    assert code==0,code
    waits.append(dict(index=i,target_origin=origin,fast_before_ns=before,kernel_before_ns=kernel_before,target_ns=target,
                      fast_after_ns=after,kernel_after_ns=kernel_after,fast_lateness_ms=(after-target)/1e6,
                      kernel_lateness_ms=(kernel_after-target)/1e6))
signal.alarm(0)
print(json.dumps(dict(syscall_number=number,clocksource=Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text().strip(),
                      clock_samples=samples,waits=waits,samples_outside=sum(r['outside_ns']>0 for r in samples))))
