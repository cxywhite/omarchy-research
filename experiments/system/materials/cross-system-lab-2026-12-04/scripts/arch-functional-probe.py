"""Real, small Btrfs snapshot and process-limit checks; preserve all fixtures."""
import json
import pathlib
import subprocess
import time

ROOT = pathlib.Path("/var/lib/cross-system-lab-20261204")
ROOT.mkdir(exist_ok=False)
def run(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=35)
    return {"command":args,"exit_code":result.returncode,"stdout":result.stdout,"stderr":result.stderr}
results = []
results.append(run(["btrfs","subvolume","create",str(ROOT/"live")]))
assert results[-1]["exit_code"] == 0
(ROOT/"live"/"state.txt").write_text("before\n")
results.append(run(["btrfs","subvolume","snapshot","-r",str(ROOT/"live"),str(ROOT/"snapshot-before")]))
assert results[-1]["exit_code"] == 0
with (ROOT/"live"/"state.txt").open("a") as output:
    output.write("after\n")
results.append({"case":"snapshot-keeps-old-data", "snapshot":(ROOT/"snapshot-before"/"state.txt").read_text(),"live":(ROOT/"live"/"state.txt").read_text(),"passed":(ROOT/"snapshot-before"/"state.txt").read_text()=="before\n"})
code = '''import json,time,pathlib
w=time.perf_counter(); c=time.process_time(); x=0
while time.perf_counter()-w<3:
 for i in range(5000): x+=i
g=pathlib.Path('/sys/fs/cgroup')/pathlib.Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
print(json.dumps({'cpu_seconds':time.process_time()-c,'wall_seconds':time.perf_counter()-w,'cpu_max':(g/'cpu.max').read_text().strip(),'cpu_stat':(g/'cpu.stat').read_text()}))
'''
for cap in (100,50):
    results.append(run(["systemd-run","--unit=cross-system-cpu-"+str(cap),"--wait","--pipe","--property=CPUQuota="+str(cap)+"%","--property=MemoryMax=128M","--property=TasksMax=16","/usr/bin/python","-c",code]))
memory_code = '''import resource,json
resource.setrlimit(resource.RLIMIT_AS,(96*1024*1024,96*1024*1024))
try:
 a=bytearray(128*1024*1024)
 print(json.dumps({'bounded_allocation_rejected':False}))
except MemoryError:
 print(json.dumps({'bounded_allocation_rejected':True}))
'''
results.append(run(["systemd-run","--unit=cross-system-address-limit","--wait","--pipe","--property=MemoryMax=160M","--property=TasksMax=16","/usr/bin/python","-c",memory_code]))
print(json.dumps(results, indent=2))
