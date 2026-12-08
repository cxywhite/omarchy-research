"""Correlate per-CPU local timer interrupt counts with blocking and active phases."""
import json
import os
from pathlib import Path
import time

os.sched_setaffinity(0,{2})
def counters(path,names):
    result={}
    for line in Path(path).read_text().splitlines():
        parts=line.split()
        if parts and parts[0].rstrip(':') in names:
            values=[]
            for value in parts[1:]:
                if not value.isdigit():break
                values.append(int(value))
            result[parts[0].rstrip(':')]=values
    return result
rows=[]
for mode in ('sleep','busy','busy','sleep'):
    irq_before=counters('/proc/interrupts',{'LOC','RES','CAL'})
    soft_before=counters('/proc/softirqs',{'TIMER','HRTIMER','SCHED'})
    start=time.monotonic();cpu_start=time.process_time()
    if mode=='sleep':time.sleep(2)
    else:
        while time.monotonic()-start<2:pass
    elapsed=time.monotonic()-start;cpu=time.process_time()-cpu_start
    irq_after=counters('/proc/interrupts',{'LOC','RES','CAL'})
    soft_after=counters('/proc/softirqs',{'TIMER','HRTIMER','SCHED'})
    rows.append(dict(mode=mode,elapsed=elapsed,cpu_seconds=cpu,
                     irq_delta={k:[b-a for a,b in zip(v,irq_after[k])] for k,v in irq_before.items()},
                     softirq_delta={k:[b-a for a,b in zip(v,soft_after[k])] for k,v in soft_before.items()}))
clockevents={}
for p in Path('/sys/devices/system/clockevents').glob('clockevent*/current_device'):
    clockevents[p.parent.name]=p.read_text().strip()
print(json.dumps(dict(clockevents=clockevents,affinity=sorted(os.sched_getaffinity(0)),rows=rows)))
