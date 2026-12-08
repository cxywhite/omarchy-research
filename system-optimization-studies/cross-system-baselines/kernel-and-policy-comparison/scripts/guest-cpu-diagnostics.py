from pathlib import Path
import json,os,subprocess,sys,time
if len(sys.argv)>1:
 t0=time.monotonic();c0=time.process_time();s0=Path('/proc/self/schedstat').read_text().split();n=0
 while time.monotonic()-t0<.5:
  for _ in range(1000):n+=1
 print(json.dumps({'affinity':sorted(os.sched_getaffinity(0)),'wall':time.monotonic()-t0,'cpu':time.process_time()-c0,'sched_before':s0,'sched_after':Path('/proc/self/schedstat').read_text().split(),'iterations':n}))
 sys.exit()
r={}
for cpu in sorted(os.sched_getaffinity(0)):
 p=subprocess.run(['taskset','-c',str(cpu),'python3','-B',str(Path(__file__).resolve()),'child'],capture_output=True,text=True,timeout=4)
 r[str(cpu)]={'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
for unit in ['user@'+str(os.getuid())+'.service','app.slice','session.slice']:
 args=['systemctl']+(['--user'] if unit.endswith('slice') else [])+['show',unit,'-p','ManagedOOMMemoryPressure','-p','ManagedOOMSwap','-p','ControlGroup']
 p=subprocess.run(args,capture_output=True,text=True,timeout=10);r[unit]=p.stdout
print(json.dumps(r,indent=2))
