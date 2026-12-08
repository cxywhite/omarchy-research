"""Read timer-relevant kernel messages without altering tracing or scheduler state."""
import json,pathlib,subprocess
r=subprocess.run(['journalctl','-k','-b','--no-pager','-o','short-monotonic'],capture_output=True,text=True,timeout=20)
terms=['clocksource','tsc:','watchdog','stall','soft lockup','hard lockup','timekeeping','hrtimer','timer interrupt','lost tick','rcu:','kvm-clock','APIC']
selected=[line for line in r.stdout.splitlines() if any(t.lower() in line.lower() for t in terms)]
print(json.dumps({'exit_code':r.returncode,'stderr':r.stderr,'selected_messages':selected,'clocksource':pathlib.Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text(),'cmdline':pathlib.Path('/proc/cmdline').read_text(),'scheduler_stats_enabled':pathlib.Path('/proc/sys/kernel/sched_schedstats').read_text()}))
