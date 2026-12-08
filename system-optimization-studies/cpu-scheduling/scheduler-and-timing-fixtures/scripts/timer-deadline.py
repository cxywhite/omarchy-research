"""Read timer deadlines while one bounded child performs timed waits."""
import json
import os
import re
import subprocess
import sys
import time

os.sched_setaffinity(0,{0})
child_code=r'''
import json,os,time
os.sched_setaffinity(0,{2});print('ready',flush=True)
rows=[]
for i in range(20):
 start=time.monotonic_ns();time.sleep(.05);end=time.monotonic_ns()
 rows.append(dict(index=i,start_ns=start,end_ns=end,elapsed_ms=(end-start)/1e6))
print(json.dumps(rows))
'''
p=subprocess.Popen([sys.executable,'-B','-c',child_code],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
assert p.stdout.readline().strip()=='ready'
samples=[];start=time.monotonic()
for i in range(12):
    target=start+i*.1
    while time.monotonic()<target:pass
    before=time.monotonic_ns()
    r=subprocess.run(['sudo','-n','cat','/proc/timer_list'],capture_output=True,text=True,timeout=5)
    after=time.monotonic_ns();assert r.returncode==0,r.stderr
    text=r.stdout
    section=re.search(r'^cpu: 2\n(.*?)(?=^cpu: |^Tick Device:|\Z)',text,re.M|re.S)
    timer_now=re.search(r'now at (\d+) nsecs',text)
    samples.append(dict(index=i,before_ns=before,after_ns=after,timer_now_ns=int(timer_now.group(1)) if timer_now else None,
                        cpu2=section.group(0) if section else '',wakeup_lines=[line for line in text.splitlines() if 'hrtimer_wakeup' in line]))
out,err=p.communicate(timeout=10)
assert p.returncode==0,err
rows=json.loads(out);assert len(rows)==20
print(json.dumps(dict(child_pid=p.pid,samples=samples,waits=rows,observer_affinity=sorted(os.sched_getaffinity(0)))))
