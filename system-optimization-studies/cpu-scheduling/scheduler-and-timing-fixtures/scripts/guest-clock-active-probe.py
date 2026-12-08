"""Check whether keeping one other virtual CPU active changes wakeup delay."""
import json
import os
import statistics
import subprocess
import sys
import time

os.sched_setaffinity(0,{2})
child_code='import os,time;os.sched_setaffinity(0,{5});print("ready",flush=True);end=time.monotonic()+3\nwhile time.monotonic()<end: pass'
rows=[]
for active in (False,True,True,False):
    child=None
    if active:
        child=subprocess.Popen([sys.executable,'-B','-c',child_code],stdout=subprocess.PIPE,text=True)
        assert child.stdout.readline().strip()=='ready'
    start=time.monotonic()+.05
    values=[]
    for i in range(40):
        target=start+.05*i
        remaining=target-time.monotonic()
        if remaining>0:time.sleep(remaining)
        values.append(max(0,(time.monotonic()-target)*1000))
    if child:
        child.wait(timeout=5)
        assert child.returncode==0
    rows.append(dict(other_cpu_active=active,p95_ms=sorted(values)[37],max_ms=max(values),median_ms=statistics.median(values),raw_ms=values))
print(json.dumps(rows))
