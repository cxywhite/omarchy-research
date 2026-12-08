import gzip
import json
import os
import pathlib
import platform
import subprocess
import time
def run(args):
    r=subprocess.run(args,capture_output=True,text=True,timeout=20)
    return {"exit_code":r.returncode,"stdout":r.stdout,"stderr":r.stderr}
files={}
for name in ("/proc/sys/kernel/sched_bore","/proc/sys/kernel/sched_autogroup_enabled","/proc/sys/vm/swappiness","/proc/sys/vm/vfs_cache_pressure","/proc/sys/vm/dirty_ratio","/proc/sys/vm/dirty_background_ratio","/sys/devices/system/clocksource/clocksource0/current_clocksource","/sys/fs/cgroup/cgroup.controllers","/proc/meminfo"):
    p=pathlib.Path(name)
    if p.exists(): files[name]=p.read_text()
configuration=[]
if pathlib.Path("/proc/config.gz").exists():
    for line in gzip.open("/proc/config.gz","rt"):
        if any(x in line for x in ("BORE","ADIOS","HZ_","PREEMPT","SCHED_AUTOGROUP","FAIR_GROUP_SCHED")):
            configuration.append(line.strip())
result={"kernel":platform.release(),"python":platform.python_version(),"cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)),"files":files,"kernel_config":configuration,"clocks":{name:str(time.get_clock_info(name)) for name in ("monotonic","perf_counter","process_time")},"mounts":run(["findmnt","-t","btrfs,vboxsf"]),"block_devices":run(["lsblk","-o","NAME,SIZE,FSTYPE,MOUNTPOINTS"]),"swap":run(["swapon","--show","--bytes"]),"gpu":run(["lspci","-nnk"]),"services":run(["systemctl","list-units","--type=service","--state=running","--no-pager"]),"vboxservice_enabled":run(["systemctl","is-enabled","vboxservice.service"]),"default_target":run(["systemctl","get-default"]),"processes":run(["ps","-eo","pid,comm,nlwp,ni,pcpu,rss","--sort=-pcpu"])}
print(json.dumps(result,indent=2))
