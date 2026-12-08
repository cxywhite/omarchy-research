"""Bounded own-process latency counters, no scheduler or clock changes."""
import json,os,pathlib,subprocess,time
def read(p):
 try:return pathlib.Path(p).read_text()
 except OSError as e:return str(e)
def snap():return {'time':time.monotonic(),'schedstat':read('/proc/self/schedstat'),'status':read('/proc/self/status')}
os.sched_setaffinity(0,{2});result={'scheduler_stats_enabled':read('/proc/sys/kernel/sched_schedstats'),'cases':[]}
for affinity in [None,2,3,None]:
 child=None
 if affinity is not None:
  script='import os,time;os.sched_setaffinity(0,{'+str(affinity)+'});deadline=time.monotonic()+3\nwhile time.monotonic()<deadline: pass'
  child=subprocess.Popen(['/opt/cross-system-native311/bin/python3.11','-B','-c',script],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 events=[]
 for _ in range(30):
  before=snap();time.sleep(.05);after=snap();events.append({'before':before,'after':after,'peer_running':child is not None and child.poll() is None})
 if child is not None:out,err=child.communicate(timeout=5)
 result['cases'].append({'peer_cpu':affinity,'events':events})
print(json.dumps(result))
