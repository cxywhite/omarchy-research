"""Compare clock rates and wakeups without changing any clocksource."""
import argparse,json,pathlib,subprocess,time
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('label');a=p.parse_args()
assert a.label.replace('-','').isalnum();dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists()
port,user,alias=(22417,'wt',22407) if a.machine=='omarchy4g' else (22418,'lab',22408)
script=r'''
import ctypes,json,os,pathlib,select,statistics,subprocess,time
clock=lambda:{'monotonic':time.monotonic(),'raw':time.clock_gettime(time.CLOCK_MONOTONIC_RAW),'realtime':time.time(),'boottime':time.clock_gettime(time.CLOCK_BOOTTIME),'cpu':time.process_time()}
result={'clocksource':pathlib.Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text().strip(),'clock_before':clock(),'cases':[]}
lib=ctypes.CDLL(None,use_errno=True)
class TS(ctypes.Structure):_fields_=[('s',ctypes.c_long),('ns',ctypes.c_long)]
class Timer(ctypes.Structure):_fields_=[('interval',TS),('value',TS)]
lib.timerfd_create.argtypes=[ctypes.c_int,ctypes.c_int];lib.timerfd_create.restype=ctypes.c_int
lib.timerfd_settime.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.POINTER(Timer),ctypes.c_void_p]
for affinity in [None,{2,3}]:
 if affinity is not None:os.sched_setaffinity(0,affinity)
 for kind in ['sleep','timerfd','busy']:
  events=[]
  for i in range(20):
   start=clock()
   if kind=='sleep':time.sleep(.05)
   elif kind=='timerfd':
    fd=lib.timerfd_create(1,0);assert fd>=0
    spec=Timer(TS(0,0),TS(0,50000000));assert lib.timerfd_settime(fd,0,ctypes.byref(spec),None)==0
    os.read(fd,8);os.close(fd)
   else:
    deadline=start['monotonic']+.05
    while time.monotonic()<deadline:pass
   end=clock();events.append({k:end[k]-start[k] for k in start})
  result['cases'].append({'kind':kind,'affinity':sorted(os.sched_getaffinity(0)),'events':events})
result['clock_after']=clock();result['cpu_pressure']=pathlib.Path('/proc/pressure/cpu').read_text()
print(json.dumps(result))
'''
cmd=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=[127.0.0.1]:'+str(alias),'-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1','/opt/cross-system-native311/bin/python3.11 -B -']
start=time.monotonic();r=subprocess.run(cmd,input=script.encode(),capture_output=True,timeout=60)
result={'machine':a.machine,'host_wall_seconds':time.monotonic()-start,'exit_code':r.returncode,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace')}
with dest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==result
if r.returncode:print(json.dumps(result))
else:
 import statistics
 b=json.loads(result['stdout']);print(json.dumps({'clocksource':b['clocksource'],'host_wall_s':result['host_wall_seconds'],'guest_wall_s':b['clock_after']['monotonic']-b['clock_before']['monotonic'],'cases':[{'kind':c['kind'],'affinity':c['affinity'],'median_ms':statistics.median(e['monotonic']*1000 for e in c['events']),'max_ms':max(e['monotonic']*1000 for e in c['events']),'raw_ratio':sum(e['raw'] for e in c['events'])/sum(e['monotonic'] for e in c['events'])} for c in b['cases']]}))
raise SystemExit(r.returncode)
