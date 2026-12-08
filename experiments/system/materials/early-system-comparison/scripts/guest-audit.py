from pathlib import Path
import json, os, subprocess, time
def cmd(args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=15)
    return {'rc':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}
out={'time_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'affinity':sorted(os.sched_getaffinity(0))}
for name,args in {
 'kernel':['uname','-r'],
 'packages':['pacman','-Q','linux-omarchy','systemd','btrfs-progs','python'],
 'gpu':['lspci','-nnk'],
 'filesystem':['findmnt','-n','-o','FSTYPE,OPTIONS','/'],
 'zram':['zramctl','--output','NAME,ALGORITHM,DISKSIZE,DATA,COMPR,TOTAL','--bytes'],
 'parameters':['sysctl','vm.swappiness','vm.page-cluster','vm.watermark_scale_factor','vm.dirty_background_bytes','vm.dirty_bytes','kernel.sched_bore'],
 'session':['systemctl','--user','show','session.slice','-p','CPUWeight','-p','MemoryLow','-p','MemorySwapMax','-p','MemoryMax','-p','TasksMax'],
 'apps':['systemctl','--user','show','app.slice','-p','CPUWeight','-p','ManagedOOMMemoryPressure','-p','ManagedOOMSwap'],
 'tools':['bash','-c','command -v python3 systemd-run gcc filefrag cp taskset; df -B1 /var/tmp'],
}.items():
    out[name]=cmd(args)
out['gpu']['stdout']='\n'.join(x for x in out['gpu']['stdout'].splitlines() if any(k in x for k in ['VGA','3D controller','Kernel driver','Kernel modules']))
out['memory']='\n'.join(x for x in Path('/proc/meminfo').read_text().splitlines() if x.split(':')[0] in ['MemTotal','MemAvailable','SwapTotal','SwapFree'])
out['io_schedulers']={p.parent.parent.name:p.read_text().strip() for p in Path('/sys/block').glob('*/queue/scheduler')}
out['cgroup_controllers']=Path('/sys/fs/cgroup/cgroup.controllers').read_text().strip()
print(json.dumps(out,ensure_ascii=False,indent=2))
