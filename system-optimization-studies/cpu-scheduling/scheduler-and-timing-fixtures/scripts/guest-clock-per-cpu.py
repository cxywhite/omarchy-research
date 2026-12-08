"""Read-only per-CPU blocking timer calibration; each phase lasts two seconds."""
import json
import os
from pathlib import Path
import statistics
import time

rows=[]
allowed=sorted(os.sched_getaffinity(0))
for cpu in allowed:
    os.sched_setaffinity(0,{cpu})
    start=time.monotonic()+.05
    cpu_before=time.process_time()
    delays=[]
    for i in range(40):
        target=start+.05*i
        remaining=target-time.monotonic()
        if remaining>0:time.sleep(remaining)
        delays.append(max(0,(time.monotonic()-target)*1000))
    rows.append(dict(cpu=cpu,median_ms=statistics.median(delays),p95_ms=sorted(delays)[37],
                     max_ms=max(delays),raw_ms=delays,cpu_seconds=time.process_time()-cpu_before))
print(json.dumps(dict(clocksource=Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text().strip(),
                      nice=os.getpriority(os.PRIO_PROCESS,0),rows=rows)))
