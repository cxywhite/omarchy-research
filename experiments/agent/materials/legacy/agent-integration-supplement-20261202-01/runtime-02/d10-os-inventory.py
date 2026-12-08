import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
p,env=case('os-inventory')
for label,argv in [
 ('kernel',['uname','-srmo']),
 ('distribution',['cat','/etc/os-release']),
 ('base-packages',['pacman','-Q','omarchy','linux','systemd','btrfs-progs','snapper','limine','scx-scheds','scx-tools','ananicy-cpp','zram-generator']),
 ('root-filesystem',['findmnt','-no','SOURCE,FSTYPE,OPTIONS','/']),
 ('test-filesystem',['findmnt','-no','SOURCE,FSTYPE,OPTIONS','--target',str(ROOT)]),
 ('user-slice',['systemctl','--user','show','-p','ControlGroup','-p','DefaultCPUAccounting','-p','DefaultMemoryAccounting']),
 ('resource-services',['systemctl','show','scx.service','scx_loader.service','ananicy-cpp.service','systemd-oomd.service','systemd-zram-setup@zram0.service','-p','Id','-p','LoadState','-p','ActiveState','-p','FragmentPath']),
 ('compression',['zramctl','--output','NAME,ALGORITHM,DISKSIZE,DATA,COMPR,TOTAL']),
 ('user-run-help',['systemd-run','--help']),
]:
    try:run('os-'+label,argv,env,p/'work',timeout=25)
    except FileNotFoundError as ex:print('COMMAND_UNAVAILABLE',label,str(ex))
files=['/sys/fs/cgroup/cgroup.controllers','/sys/fs/cgroup/cgroup.subtree_control','/proc/self/cgroup','/sys/kernel/sched_ext/state','/sys/kernel/sched_ext/root/ops','/proc/sys/vm/swappiness','/proc/sys/vm/vfs_cache_pressure','/proc/pressure/cpu','/proc/pressure/memory','/proc/pressure/io']
values={}
for name in files:
    try:values[name]=pathlib.Path(name).read_text()
    except (FileNotFoundError,PermissionError) as ex:values[name]={'error':type(ex).__name__}
print('OS_VALUES',json.dumps(values));write(ROOT/'evidence/os-values.json',json.dumps(values,indent=2))
source=ROOT/'os-sources';source.mkdir()
names=[]
for f in pathlib.Path('/usr/bin').glob('omarchy-*'):
    if any(s in f.name for s in ['snapshot','snapper','limine','update','cgroup','sched','resource']):
        names.append(f.name)
        if f.is_file() and f.stat().st_size<150000:
            data=f.read_bytes()
            if b'\x00' not in data:
                write(source/f.name,data)
                if any(s in f.name for s in ['snapshot','snapper','limine','update-system','update-perform']):print('OS_SOURCE',f.name,data.decode(errors='replace'))
print('OS_SCRIPT_NAMES',json.dumps(names))
print('RESOURCE_TOOL_PATHS',json.dumps({n:__import__('shutil').which(n,path=env['PATH']) for n in ['btrfs','filefrag','chrt','taskset','systemd-run','systemctl','strace']}))
