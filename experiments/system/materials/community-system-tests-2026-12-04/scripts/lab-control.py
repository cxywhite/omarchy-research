"""Scoped VM control and guest commands with append-only experiment records."""
import argparse, ctypes, datetime, hashlib, json, pathlib, shutil, subprocess, sys, time

ROOT=pathlib.Path(__file__).resolve().parents[1]
OLD=ROOT.parent/'cross-system-lab-2026-12-04'
VBOX=r'D:\App\VirtualBox\VBoxManage.exe'
PYTHON='/opt/cross-system-native311/bin/python3.11'
MACHINES={'omarchy':('Omarchy-Resume-Comparison-20261204',22407,'wt'),
          'arch':('Arch-Matched-Comparison-20261204',22408,'lab')}
sys.stdout.reconfigure(encoding='utf-8')

class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load_percent',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ['physical_total','physical_available','page_total','page_available','virtual_total','virtual_available','extended_available']]

def sample():
    idle,kernel,user=ctypes.c_ulonglong(),ctypes.c_ulonglong(),ctypes.c_ulonglong()
    assert ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user))
    m=Memory();m.length=ctypes.sizeof(m)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {'monotonic':time.monotonic(),'idle_ticks':idle.value,'total_ticks':kernel.value+user.value,'available_bytes':m.physical_available,'total_bytes':m.physical_total}

def command(args, input_data=None, timeout=120):
    t=time.monotonic()
    r=subprocess.run(args,input=input_data,capture_output=True,timeout=timeout)
    return {'command':args,'exit_code':r.returncode,'wall_seconds':time.monotonic()-t,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace')}

def info(name):
    r=command([VBOX,'showvminfo',name,'--machinereadable'])
    if r['exit_code']:raise RuntimeError(r)
    return r,dict(line.split('=',1) for line in r['stdout'].splitlines() if '=' in line)

def save_json(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as f:json.dump(data,f,ensure_ascii=False,indent=2)
    assert json.loads(path.read_text(encoding='utf-8'))==data

def preserve(path,folder):
    source=pathlib.Path(path)
    dest=folder/source.name
    folder.mkdir(parents=True,exist_ok=True)
    if dest.exists():raise FileExistsError(dest)
    with source.open('rb') as a,dest.open('xb') as b:shutil.copyfileobj(a,b,1024*1024)
    def digest(p):
        h=hashlib.sha256()
        with p.open('rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
        return h.hexdigest()
    before=digest(source);after=digest(dest)
    assert before==after
    return {'source':str(source),'backup':str(dest),'bytes':source.stat().st_size,'sha256':after}

p=argparse.ArgumentParser()
p.add_argument('action',choices=['audit','start','save','guest'])
p.add_argument('label')
p.add_argument('--machine',choices=MACHINES)
p.add_argument('--script',type=pathlib.Path)
p.add_argument('--command')
p.add_argument('--timeout',type=int,default=120)
a=p.parse_args()
assert a.label.replace('-','').isalnum()
target=ROOT/'evidence'/(a.label+'.json')
assert not target.exists(),'Preserve prior evidence'
record={'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'action':a.action,'label':a.label,'host_before':sample(),'commands':[]}
def invoke(args,**kwargs):
    r=command(args,**kwargs);record['commands'].append(r)
    if r['exit_code']:raise RuntimeError({'exit_code':r['exit_code'],'stderr':r['stderr']})
    return r
try:
    run=invoke([VBOX,'list','runningvms'])['stdout'].strip().splitlines()
    record['running_before']=run
    if a.action=='audit':
        record['machines']={}
        for key,(name,port,user) in MACHINES.items():
            raw,fields=info(name)
            record['machines'][key]={'fields':fields,'raw':raw['stdout']}
        raw,fields=info('Omarchy')
        record['original_vm_fields']=fields
    else:
        assert a.machine
        name,port,user=MACHINES[a.machine]
        raw,fields=info(name);record['hardware_before']=fields
        for k,v in {'memory':'6144','cpus':'6','cpuexecutioncap':'100','vmprocpriority':'"normal"','graphicscontroller':'"vboxsvga"','vram':'256'}.items():assert fields.get(k)==v,(k,fields.get(k))
        if a.action=='start':
            assert not run,'Another VM is running'
            assert fields['VMState']=='"saved"'
            folder=ROOT/'backups'/a.label
            paths=[fields['CfgFile'].strip('"').replace('\\\\','\\'),fields['VMStateFile'].strip('"')]
            record['preserved']=[preserve(path,folder) for path in paths]
            invoke([VBOX,'startvm',name,'--type','headless'],timeout=120)
        elif a.action=='save':
            assert len(run)==1 and run[0].startswith('"'+name+'" ')
            invoke([VBOX,'controlvm',name,'savestate'],timeout=120)
        else:
            assert len(run)==1 and run[0].startswith('"'+name+'" ')
            args=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=10','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1']
            cmd=a.command or ('sudo -n '+PYTHON+' -B -')
            record['guest_script_sha256']=hashlib.sha256(a.script.read_bytes()).hexdigest() if a.script else None
            invoke(args+[cmd],input_data=a.script.read_bytes() if a.script else None,timeout=a.timeout)
    record['status']='passed'
except Exception as error:
    record['status']='failed';record['error']=repr(error)
finally:
    record['host_after']=sample()
    save_json(target,record)
print(json.dumps({'label':a.label,'status':record['status'],'host_available_mib':round(record['host_after']['available_bytes']/1024**2),'evidence':str(target),'error':record.get('error'),'last_output':record['commands'][-1]['stdout'][-9000:] if record['commands'] else ''},ensure_ascii=False,indent=2))
raise SystemExit(0 if record['status']=='passed' else 1)
