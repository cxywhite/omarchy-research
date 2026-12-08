"""Compare a timed sleep with pipe notification from a bounded active producer."""
import json
import math
import os
import subprocess
import sys
import time

os.sched_setaffinity(0,{2})
producer=r'''
import json,os,sys,time
os.sched_setaffinity(0,{int(sys.argv[1])})
start=time.monotonic()+.2
for i in range(30):
 target=start+i*.05
 while time.monotonic()<target:pass
 sent=time.monotonic()
 print(json.dumps(dict(index=i,target=target,sent=sent)),flush=True)
'''
rows=[]
for cpu in (3,2,2,3):
    p=subprocess.Popen([sys.executable,'-B','-c',producer,str(cpu)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    events=[]
    for line in p.stdout:
        received=time.monotonic();event=json.loads(line)
        event['received']=received
        event['send_lateness_ms']=(event['sent']-event['target'])*1000
        event['delivery_ms']=(received-event['sent'])*1000
        events.append(event)
    p.wait(timeout=5)
    assert p.returncode==0 and len(events)==30,p.stderr.read()
    rows.append(dict(producer_cpu=cpu,consumer_cpu=2,events=events,
                     delivery_p95_ms=sorted(x['delivery_ms'] for x in events)[28],
                     send_p95_ms=sorted(x['send_lateness_ms'] for x in events)[28]))
print(json.dumps(rows))
