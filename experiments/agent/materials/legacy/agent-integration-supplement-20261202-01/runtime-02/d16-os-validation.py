import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
p,env=case('os-validation-details')
for name in ['/etc/sysctl.d/99-omarchy-sysctl.conf','/etc/systemd/oomd.conf']:
    f=pathlib.Path(name)
    if f.exists():
        data=f.read_bytes();write(ROOT/'os-sources'/name.strip('/').replace('/','__'),data);print('OS_CONFIG_DETAIL',name,data.decode())
run('os-zram-effective-config',['systemd-analyze','cat-config','systemd/zram-generator.conf'],env,p/'work')
run('os-user-resource-policy',['systemctl','show','user@1000.service','user-1000.slice','-p','Id','-p','MemoryMax','-p','MemoryHigh','-p','CPUWeight','-p','ManagedOOMMemoryPressure','-p','ManagedOOMSwap'],env,p/'work')
for directory,pattern in [('/usr/lib/systemd/system','*snapper*'),('/usr/share/libalpm/hooks','*snapper*')]:
    for f in pathlib.Path(directory).glob(pattern):
        if f.is_file():
            data=f.read_bytes();dest=ROOT/'os-sources'/str(f).strip('/').replace('/','__')
            if not dest.exists():write(dest,data)
            print('SNAPSHOT_UNIT_OR_HOOK',str(f),data.decode())
metadata={}
for name in ['/etc/snapper/configs/root','/boot/limine.conf','/boot/limine-snapshots.conf']:
    f=pathlib.Path(name)
    try:
        text=f.read_text();entry={'exists':True,'sha256':hashlib.sha256(text.encode()).hexdigest(),'size':len(text.encode())}
        if 'snapper/configs' in name:entry['settings']=[line for line in text.splitlines() if line.startswith(('FSTYPE=','SUBVOLUME=','TIMELINE_CREATE=','NUMBER_CLEANUP=','NUMBER_LIMIT='))]
        else:entry['snapshot_reference_lines']=sum('snapshot' in line.lower() for line in text.splitlines());entry['title_lines']=[line for line in text.splitlines() if line.startswith('/')][:30]
        metadata[name]=entry
    except (PermissionError,FileNotFoundError) as ex:metadata[name]={'error':type(ex).__name__}
write(ROOT/'evidence/snapshot-existing-metadata.json',json.dumps(metadata,indent=2));print('SNAPSHOT_METADATA',json.dumps(metadata))
source=(ROOT/'os-sources/omarchy-update').read_text()
checks={'snapshot_before_system_packages':source.index('  omarchy-snapshot create')<source.index('  omarchy-update-system-pkgs'),'snapshot_failure_continues_with_warning':'Continuing the update without a snapshot.' in source,'disk_space_check_precedes_snapshot':source.index('omarchy-update-requires-free-space')<source.index('  omarchy-snapshot create'),'update_lock_present':'omarchy-update-lock run' in source,'stay_awake_covers_packages':source.index('  omarchy-update-stay-awake start')<source.index('  omarchy-update-system-pkgs')<source.index('  omarchy-update-stay-awake stop')}
write(ROOT/'evidence/update-chain-source-check.json',json.dumps(checks,indent=2));print('UPDATE_SOURCE_CHECK',json.dumps(checks))
probe=r"""import os,time,pathlib,json,hashlib
cg=pathlib.Path('/proc/self/cgroup').read_text().strip().split('::',1)[1];base=pathlib.Path('/sys/fs/cgroup'+cg)
def sample():
    return {'monotonic':time.monotonic(),'raw':time.clock_gettime(time.CLOCK_MONOTONIC_RAW),'boottime':time.clock_gettime(time.CLOCK_BOOTTIME),'realtime':time.time(),'cpu':time.process_time(),'cpu_stat':{k:int(v) for k,v in [line.split() for line in (base/'cpu.stat').read_text().splitlines()]}}
before=sample();count=0;data=b'x'*65536
while time.clock_gettime(time.CLOCK_MONOTONIC_RAW)-before['raw']<10:
    hashlib.sha256(data).digest();count+=1
after=sample();deltas={k:after[k]-before[k] for k in ['monotonic','raw','boottime','realtime','cpu']}
print(json.dumps({'pid':os.getpid(),'cgroup':cg,'cpu_max':(base/'cpu.max').read_text().strip(),'clock_deltas':deltas,'cpu_ratio_raw':deltas['cpu']/deltas['raw'],'cpu_stat_delta':{k:after['cpu_stat'][k]-before['cpu_stat'][k] for k in before['cpu_stat']},'iterations':count}))
"""
write(ROOT/'cpu-clock-probe.py',probe)
rows=[]
for quota in [50,100]:
    unit='omarchy-lab-r02-clock-'+str(quota)
    pre=run(unit+'-preflight',['systemctl','--user','show',unit+'.scope','-p','LoadState'],env,p/'work');assert 'LoadState=not-found' in pre['stdout']
    result=run(unit,['systemd-run','--user','--scope','--unit='+unit,'-p','CPUQuota='+str(quota)+'%','-p','MemoryMax=128M','-p','TasksMax=16','/usr/bin/python3','-B',str(ROOT/'cpu-clock-probe.py')],env,p/'work',timeout=35)
    if result['exit_code']==0:
        item=json.loads(result['stdout'].strip().splitlines()[-1]);item['quota_percent']=quota;rows.append(item)
write(ROOT/'evidence/cpu-clock-results.json',json.dumps(rows,indent=2));print('CPU_CLOCK_RESULTS',json.dumps(rows))
