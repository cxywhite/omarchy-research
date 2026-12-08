"""Read effective resource controls and compare busy/sleep timer wakeups."""
import json
import os
from pathlib import Path
import statistics
import time

os.sched_setaffinity(0,{2,3})
cg = Path('/sys/fs/cgroup') / Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
weight = (cg/'cpu.weight').read_text().strip()
nice = os.getpriority(os.PRIO_PROCESS,0)
assert weight=='20' and nice==10 and os.sched_getaffinity(0)=={2,3}, (weight,nice,os.sched_getaffinity(0))
measure={}
for mode in ('sleep','spin'):
    start=time.monotonic()+.1
    delays=[]
    for i in range(40):
        target=start+.05*i
        if mode=='sleep':
            remaining=target-time.monotonic()
            if remaining>0: time.sleep(remaining)
        else:
            while time.monotonic()<target: pass
        delays.append(max(0,(time.monotonic()-target)*1000))
    measure[mode]=dict(median_ms=statistics.median(delays),p95_ms=sorted(delays)[37],max_ms=max(delays),raw_ms=delays)
print(json.dumps(dict(cgroup=str(cg),cpu_weight=weight,nice=nice,affinity=sorted(os.sched_getaffinity(0)),timer=measure)))
