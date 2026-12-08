"""Temporarily isolate benchmark CPUs, then restore both background slices."""
import json
import os
import pathlib
import signal
import subprocess
import sys
import time

def run(args,check=True):
    r=subprocess.run(args,capture_output=True,text=True,timeout=360)
    if check and r.returncode:
        raise RuntimeError({'command':args,'stdout':r.stdout,'stderr':r.stderr})
    return r

def cpu_ticks():
    values={}
    for line in pathlib.Path('/proc/stat').read_text().splitlines():
        fields=line.split()
        if fields[0] in ['cpu2','cpu3','cpu4','cpu5']:
            x=list(map(int,fields[1:9]))
            values[fields[0]]={'total':sum(x),'busy':sum(x)-x[3]-x[4]-x[7],'steal':x[7]}
    return values

def idle_probe():
    before=cpu_ticks()
    started=time.monotonic()
    time.sleep(3)
    after=cpu_ticks()
    elapsed=time.monotonic()-started
    expected=elapsed*os.sysconf('SC_CLK_TCK')
    return {'wall_s':elapsed,'before':before,'after':after,
            'busy_fraction':{k:(after[k]['busy']-v['busy'])/expected for k,v in before.items()},
            'accounting_coverage':{k:(after[k]['total']-v['total'])/expected for k,v in before.items()}}

def interrupted(signum,frame):
    raise RuntimeError('Session interrupted; restoring slice masks')

signal.signal(signal.SIGTERM,interrupted)
args=sys.argv[1:]
assert args and args[0].replace('-','').isalnum()
label=args[0]
payload='system-bench.py'
if '--policy-probe' in args:
    args.remove('--policy-probe')
    payload='policy-probe.py'
original={unit:run(['systemctl','show',unit,'-p','AllowedCPUs','--value']).stdout.strip() for unit in ['system.slice','user.slice']}
record={'label':label,'original_cpu_masks':original}
try:
    for unit in original:
        run(['systemctl','set-property','--runtime',unit,'AllowedCPUs=0-1'])
    record['background_cpu_masks']={unit:run(['systemctl','show',unit,'-p','AllowedCPUs','--value']).stdout.strip() for unit in original}
    record['idle_probes']=[]
    for attempt in range(3):
        idle=idle_probe()
        record['idle_probes'].append(idle)
        if max(idle['busy_fraction'].values())<.05:
            break
    else:
        raise RuntimeError('Reserved benchmark CPUs did not become idle enough')
    invocation=['systemd-run','--quiet','--wait','--pipe','--unit=crossbench-'+label,'--slice=crossbench.slice',
        '-p','AllowedCPUs=2-5','-p','CPUWeight=100','-p','MemoryMax=768M','-p','MemorySwapMax=0','-p','TasksMax=128',
        '/usr/bin/env','/opt/cross-system-native311/bin/python3.11','-B','/opt/cross-system-assets/'+payload,'--label',label]+args[1:]
    if '--mode' in args and args[args.index('--mode')+1]=='pageout':
        invocation[invocation.index('MemorySwapMax=0')]='MemorySwapMax=256M'
    started=time.perf_counter()
    result=run(invocation,False)
    record.update(command_wall_s=time.perf_counter()-started,exit_code=result.returncode,stderr=result.stderr)
    try:
        record['benchmark']=json.loads(result.stdout)
    except ValueError:
        record['stdout']=result.stdout
except Exception as error:
    record.update(exit_code=1,error=repr(error))
finally:
    for unit,value in original.items():
        run(['systemctl','set-property','--runtime',unit,'AllowedCPUs='+value])
    record['restored_cpu_masks']={unit:run(['systemctl','show',unit,'-p','AllowedCPUs','--value']).stdout.strip() for unit in original}
    assert record['restored_cpu_masks']==original
print(json.dumps(record,separators=(',',':')))
raise SystemExit(record.get('exit_code',1))
