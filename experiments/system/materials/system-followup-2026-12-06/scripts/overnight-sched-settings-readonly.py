"""Read a fixed allowlist of scheduling/timer settings; no configuration writes."""
import json
from pathlib import Path

paths=['/sys/kernel/debug/sched/base_slice_ns','/sys/kernel/debug/sched/features',
       '/sys/kernel/debug/sched/latency_warn_ms','/sys/kernel/debug/sched/tunable_scaling',
       '/proc/sys/kernel/sched_cgroup_mode','/proc/sys/kernel/sched_bore',
       '/proc/sys/kernel/sched_autogroup_enabled','/sys/devices/system/cpu/cpu2/clockevent/current_device',
       '/sys/devices/system/clocksource/clocksource0/current_clocksource','/proc/cmdline']
rows=[]
for path in paths:
    try:rows.append(dict(path=path,text=Path(path).read_text()))
    except OSError as exc:rows.append(dict(path=path,error=str(exc)))
print(json.dumps(rows))
