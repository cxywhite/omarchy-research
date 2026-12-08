"""Capture one serial lab run plus host CPU/memory conditions; preserve outputs."""
import argparse
import ctypes
import datetime
import hashlib
import json
import pathlib
import subprocess
import threading
import time

ROOT=pathlib.Path(__file__).resolve().parents[1]
VBOX=r'D:\App\VirtualBox\VBoxManage.exe'
MACHINES={22408:('Arch-Matched-Comparison-20261204','lab'),22407:('Omarchy-Resume-Comparison-20261204','wt')}

class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load_percent',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ['physical_total','physical_available','page_total','page_available','virtual_total','virtual_available','extended_available']]

def host_sample():
    idle,kernel,user=ctypes.c_ulonglong(),ctypes.c_ulonglong(),ctypes.c_ulonglong()
    assert ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user))
    memory=Memory()
    memory.length=ctypes.sizeof(Memory)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    return {'monotonic_s':time.perf_counter(),'idle_ticks':idle.value,'total_ticks':kernel.value+user.value,'memory_available_bytes':memory.physical_available,'memory_load_percent':memory.load_percent}

def cpu_between(a,b):
    return 1-(b['idle_ticks']-a['idle_ticks'])/max(1,b['total_ticks']-a['total_ticks'])

p=argparse.ArgumentParser()
p.add_argument('label')
p.add_argument('--port',type=int,choices=list(MACHINES),required=True)
p.add_argument('--mode',choices=['full','scheduler','clock','cpu','compression','pageout','quota','ioscheduler'],default='full')
p.add_argument('--repetitions',type=int,default=5)
p.add_argument('--bore',type=int,choices=[0,1])
a=p.parse_args()
assert a.label.replace('-','').isalnum()
target=ROOT/'evidence'/(a.label+'.json')
if target.exists():
    raise FileExistsError('Preserving prior run')
vm,user=MACHINES[a.port]
running=subprocess.run([VBOX,'list','runningvms'],capture_output=True,text=True,check=True).stdout.strip().splitlines()
if len(running)!=1 or not running[0].startswith('"'+vm+'" '):
    raise RuntimeError('Require exactly the intended VM running')
hardware=subprocess.run([VBOX,'showvminfo',vm,'--machinereadable'],capture_output=True,text=True,check=True).stdout
for required in ['memory=6144','cpus=6','cpuexecutioncap=100','vmprocpriority="normal"','vram=256','graphicscontroller="vboxsvga"']:
    if required not in hardware.splitlines():
        raise RuntimeError('Hardware mismatch: '+required)
samples=[]
idle_probes=[]
for attempt in range(6):
    samples.append(host_sample())
    time.sleep(5)
    samples.append(host_sample())
    idle_load=cpu_between(samples[-2],samples[-1])
    idle_probes.append({'attempt':attempt,'cpu_fraction':idle_load,'memory_available_bytes':samples[-1]['memory_available_bytes']})
    if idle_load<=.20 and samples[-1]['memory_available_bytes']>=1024**3:
        break
else:
    rejection={'label':a.label,'exit_code':125,'measurement_started':False,'reason':'Host baseline busy or memory insufficient','host_idle_probes':idle_probes,'hardware':hardware}
    with target.open('x',encoding='utf8') as f:
        json.dump(rejection,f,indent=2)
    print(json.dumps(rejection,indent=2))
    raise SystemExit(125)
done=threading.Event()
def monitor():
    while not done.wait(1):
        samples.append(host_sample())
watcher=threading.Thread(target=monitor)
watcher.start()
command='sudo -n /opt/cross-system-native311/bin/python3.11 -B /opt/cross-system-assets/bench-session.py '+a.label+' --mode '+a.mode+' --repetitions '+str(a.repetitions)
if a.mode in ['compression','pageout','quota','ioscheduler']:
    command+=' --policy-probe'
if a.bore is not None:
    command+=' --bore '+str(a.bore)
ssh=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(ROOT/'access/known-hosts'),'-o','ConnectTimeout=10','-i',str(ROOT/'access/arch-lab-ed25519'),'-p',str(a.port),user+'@127.0.0.1',command]
record={'label':a.label,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':command,'hardware':hardware,'running_vms':running,'host_idle_cpu_fraction':idle_load,'host_idle_probes':idle_probes,'script_sha256':hashlib.sha256((ROOT/'guest-assets/system-bench.py').read_bytes()).hexdigest()}
started=time.perf_counter()
try:
    result=subprocess.run(ssh,capture_output=True,timeout=420)
    record.update(exit_code=result.returncode,stdout=result.stdout.decode('utf8','replace'),stderr=result.stderr.decode('utf8','replace'))
except subprocess.TimeoutExpired as error:
    record.update(exit_code=124,stdout=(error.stdout or b'').decode('utf8','replace'),stderr=(error.stderr or b'').decode('utf8','replace'),timeout=True)
finally:
    done.set()
    watcher.join()
record.update(host_wall_s=time.perf_counter()-started,host_samples=samples)
with target.open('x',encoding='utf8') as f:
    json.dump(record,f,ensure_ascii=False,indent=2)
readback=json.loads(target.read_text(encoding='utf8'))
assert readback==record
compact={k:record[k] for k in ['label','exit_code','host_idle_cpu_fraction','host_wall_s','stderr']}
try:
    parsed=json.loads(record['stdout'])
    compact['masks_restored']=parsed['restored_cpu_masks']==parsed['original_cpu_masks']
    benchmark=parsed.get('benchmark',{})
    compact['kernel']=benchmark.get('before',{}).get('kernel')
    compact['sample_count']=len(benchmark.get('samples',[]))
    compact['bench_stderr']=parsed.get('stderr')
    if not benchmark:
        compact['guest_output']=parsed.get('stdout')
except (ValueError,KeyError):
    compact['guest_output']=record['stdout'][-5000:]
print(json.dumps(compact,ensure_ascii=False,indent=2))
raise SystemExit(record['exit_code'])
