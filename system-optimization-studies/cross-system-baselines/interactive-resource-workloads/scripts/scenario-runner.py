"""Run one exact experimental action with host gates and durable evidence."""
import argparse, base64, ctypes, datetime, hashlib, importlib.util, json, pathlib, subprocess, sys, time
ROOT=pathlib.Path(__file__).resolve().parents[1]
OLD=ROOT.parent/'cross-system-lab-2026-12-04'
GUEST='/var/lib/community-system-tests-2026-12-04'
PY='/opt/cross-system-native311/bin/python3.11'
VBOX=r'D:\App\VirtualBox\VBoxManage.exe'
MACHINES={'omarchy':('Omarchy-Resume-Comparison-20261204',22407,'wt'),'arch':('Arch-Matched-Comparison-20261204',22408,'lab'),
          'omarchy4g':('omarchy-pressure-4g-2026-12-04',22417,'wt'),'arch4g':('arch-pressure-4g-2026-12-04',22418,'lab')}
spec=importlib.util.spec_from_file_location('gate',ROOT/'scripts/host-resource-gate.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
pspec=importlib.util.spec_from_file_location('pressure',ROOT/'scripts/host-pressure.py')
pressure=importlib.util.module_from_spec(pspec);pspec.loader.exec_module(pressure)
sys.stdout.reconfigure(encoding='utf-8')

def run(args,timeout=30,input=None):
    r=subprocess.run(args,input=input,capture_output=True,timeout=timeout)
    return {'exit_code':r.returncode,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace')}

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['bootstrap','inspect','run','get-result','export-binary'])
    p.add_argument('label');p.add_argument('--machine',choices=MACHINES,required=True);p.add_argument('--mode',default='cpu');p.add_argument('--seconds',type=int,default=30);p.add_argument('--count',type=int,default=0);p.add_argument('--burst',action='store_true');p.add_argument('--weight',type=int,default=100);p.add_argument('--nice',type=int,default=0);p.add_argument('--kind',default='probe');p.add_argument('--result-label')
    p.add_argument('--gate-policy',choices=['strict-v1','pressure-v1','pressure-v2'],default='strict-v1')
    p.add_argument('--preflight-seconds',type=int,choices=[5,30],default=30)
    p.add_argument('--inference-fixture',choices=['cs-inference.py','cs-inference-4g-v2.py'],default='cs-inference.py')
    a=p.parse_args();assert a.label.replace('-','').isalnum();assert 1<=a.seconds<=180
    assert a.gate_policy.startswith('pressure-') or a.preflight_seconds==30
    dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists()
    name,port,user=MACHINES[a.machine]
    compact=a.machine.endswith('4g')
    assert not (compact and a.action=='bootstrap'),'Use additive staging on preserved copies'
    ssh=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1']
    if compact:ssh[1:1]=['-o','HostKeyAlias=[127.0.0.1]:'+('22408' if a.machine.startswith('arch') else '22407')]
    record={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'arguments':vars(a),'host_initial':gate.sample(),'commands':[]}
    meter=None
    def sample():
        value=gate.sample()
        if meter is not None:value['pressure']=meter.sample()
        return value
    def checked(args,**kw):
        r=run(args,**kw);record['commands'].append({'argv':args,'result':r});assert r['exit_code']==0,r['stderr'];return r['stdout']
    try:
        running=checked([VBOX,'list','runningvms']).strip().splitlines()
        assert len(running)==1 and running[0].startswith('"'+name+'" '),'Exclusive VM window required'
        raw=checked([VBOX,'showvminfo',name,'--machinereadable'])
        assert all(x in raw.splitlines() for x in ['cpus=6','memory='+('4096' if compact else '6144'),'cpuexecutioncap=100','vmprocpriority="normal"'])
        record['hardware']=raw
        active=checked(ssh+["systemctl list-units 'crossbench-*' 'crossagent-*' 'cs-*' --type=service --state=running --no-legend --plain"]).strip()
        assert not active,'Other experimental units are running'
        payload=None
        if a.action=='bootstrap':
            files={'cs-fixture.py':(ROOT/'scripts/cs-fixture.py').read_bytes(),'cs-worker.c':(ROOT/'sources/cs-worker.c').read_bytes()}
            if (ROOT/'scripts/cs-expand.py').exists():files['cs-expand.py']=(ROOT/'scripts/cs-expand.py').read_bytes()
            binary=ROOT/'sources/cs-worker-omarchy'
            if a.machine=='arch':
                assert binary.is_file(),'Use the byte-identical Omarchy executable';files['cs-worker']=binary.read_bytes()
            values={k:base64.b64encode(v).decode('ascii') for k,v in files.items()}
            script="""import pathlib,json,base64,subprocess,hashlib,os,shutil
r=pathlib.Path(%r)
assert not r.exists(),'Keep existing guest fixture'
files=json.loads(%r)
r.mkdir();(r/'results').mkdir();(r/'data').mkdir()
for name,data in files.items():
 p=r/name
 with p.open('xb') as f:f.write(base64.b64decode(data))
if 'cs-worker' not in files:
 c=subprocess.run(['gcc','-O2','-std=c11','-pthread',str(r/'cs-worker.c'),'-o',str(r/'cs-worker')],capture_output=True,text=True,timeout=30)
 assert c.returncode==0,c.stderr
else:os.chmod(r/'cs-worker',0o755)
with (r/'log-input.bin').open('xb') as f:
 for i in range(262144):
  line=('row=%%08d state=%%s '%%(i,'ALERT' if i%%64==0 else 'NORMAL')).encode()
  f.write(line.ljust(63,b'.')+b'\\n')
compiler=subprocess.run(['gcc','--version'],capture_output=True,text=True).stdout.splitlines()[0] if shutil.which('gcc') else None
print(json.dumps({'files':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in r.iterdir() if p.is_file()},'compiler':compiler,'worker_origin':'shared_binary' if 'cs-worker' in files else 'compiled_here'}))
"""%(GUEST,json.dumps(values))
            payload=script.encode();remote='sudo -n '+PY+' -B -'
        elif a.action=='export-binary':
            remote='sudo -n '+PY+" -B -c \"import pathlib,base64;print(base64.b64encode(pathlib.Path('"+GUEST+"/cs-worker').read_bytes()).decode())\""
        elif a.action=='inspect':
            script="""import pathlib,subprocess,json,os,time
r=pathlib.Path(%r)
def run(args):
 p=subprocess.run(args,capture_output=True,text=True,timeout=10);return {'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
out={'memory':pathlib.Path('/proc/meminfo').read_text(),'services':run(['systemctl','list-units','--type=service','--state=running','--no-legend','--plain']),'sessions':run(['loginctl','list-sessions','--no-legend']),'root_filesystem':run(['findmnt','-no','SOURCE,FSTYPE,OPTIONS','/']),'fixture_exists':r.exists(),'fixture_files':[p.name for p in r.iterdir()] if r.exists() else []}
out['user_units']=run(['sudo','-n','-u',%r,'env','XDG_RUNTIME_DIR=/run/user/1000','DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus','systemctl','--user','show','app.slice','session.slice','app-models.slice','-p','CPUWeight','-p','MemoryMax','-p','ManagedOOMMemoryPressure'])
print(json.dumps(out))
"""%(GUEST,user)
            payload=script.encode();remote='sudo -n '+PY+' -B -'
        elif a.action=='get-result':
            assert a.result_label and a.result_label.replace('-','').isalnum()
            remote='sudo -n cat '+GUEST+'/results/'+a.result_label+'.json'
        else:
            if a.gate_policy.startswith('pressure-'):meter=pressure.Pressure()
            samples=[sample()]
            for _ in range(a.preflight_seconds):time.sleep(1);samples.append(sample())
            b,e=samples[0],samples[-1];busy=1-(e['idle_ticks']-b['idle_ticks'])/(e['total_ticks']-b['total_ticks'])
            record['host_gate']={'samples':samples,'cpu_percent':busy*100,'minimum_available_gib':min(x['available_bytes'] for x in samples)/2**30}
            if a.gate_policy=='strict-v1':
                assert busy<=.1 and all(x['available_bytes']>=4*2**30 for x in samples),'Host start gate not satisfied'
            else:
                if a.gate_policy=='pressure-v1':
                    assert all(x['available_bytes']>=768*2**20 for x in samples),'Host pressure gate: available memory below 768 MiB'
                assert all(v is not None for s in samples[1:] for v in s['pressure'].values()),'Host pressure gate: counter unavailable'
                assert not any(s['pressure']['windows_low_memory'] for s in samples),'Host pressure gate: Windows low-memory notification'
                assert not pressure.sustained_paging(samples),'Host pressure gate: sustained simultaneous paging'
                assert all(s['pressure']['committed_bytes']<.95*s['pressure']['commit_limit'] for s in samples[1:]),'Host pressure gate: commit limit'
            mem=checked(ssh+["awk '/^MemAvailable:/{print $2}' /proc/meminfo"])
            assert int(mem)>=(1536*1024 if compact else 3*1024**2),'Guest start gate not satisfied'
            assert a.mode in ['cpu','tree','activity','mechanism','lifecycle','expand','memory','inference','throughput'] and a.kind in ['probe','search','poll','event','tmpfs','disk']
            assert a.count in [0,1,2,4] and a.weight in [20,100,500] and a.nice in [0,10]
            target={'expand':'cs-expand.py','memory':'cs-memory-check.py','inference':a.inference_fixture,'throughput':'cs-throughput.py'}.get(a.mode,'cs-fixture.py')
            if compact and target in ['cs-expand.py','cs-fixture.py']:target=target.replace('.py','-4g-v2.py')
            if compact and a.mode=='expand':target='cs-expand-4g-v3.py'
            remote='sudo -n '+PY+' -B '+GUEST+'/'+target+' '+a.mode+' --label '+a.label+' --seconds '+str(a.seconds)+' --count '+str(a.count)+' --weight '+str(a.weight)+' --nice '+str(a.nice)+' --kind '+a.kind+(' --burst' if a.burst else '')
            if a.mode in ['lifecycle','mechanism','tree']:
                remote="sudo -n systemd-run --quiet --wait --pipe --unit=cs-"+a.label+" --slice=cscommunity20261204.slice -p MemoryMax=128M -p MemorySwapMax=0 -p TasksMax=16 -p 'CPUAffinity=2 3' "+remote.removeprefix('sudo -n ')
        record['remote_command']=remote
        if a.action!='run':
            result=run(ssh+[remote],timeout=90,input=payload);record['remote']=result
            assert result['exit_code']==0,result['stderr']
            if a.action=='export-binary':
                binary=base64.b64decode(result['stdout'].strip());path=ROOT/'sources/cs-worker-omarchy'
                with path.open('xb') as f:f.write(binary)
                assert path.read_bytes()==binary
                record['exported_binary_sha256']=hashlib.sha256(binary).hexdigest();record['remote']['stdout']='Binary preserved in sources; SHA256 recorded.'
        else:
            outpath=ROOT/'evidence'/(a.label+'-stdout.txt');errpath=ROOT/'evidence'/(a.label+'-stderr.txt')
            assert not outpath.exists() and not errpath.exists()
            with outpath.open('xb') as out,errpath.open('xb') as err:
                child=subprocess.Popen(ssh+[remote],stdout=out,stderr=err)
                monitor=[];stopped=False;started=time.monotonic()
                while child.poll() is None:
                    s=sample();monitor.append(s)
                    floor={'strict-v1':3*2**30,'pressure-v1':512*2**20,'pressure-v2':0}[a.gate_policy]
                    pressured=a.gate_policy.startswith('pressure-') and (pressure.sustained_paging(monitor) or s['pressure']['windows_low_memory'] or s['pressure']['committed_bytes']>=.95*s['pressure']['commit_limit'])
                    if (s['available_bytes']<floor or pressured or time.monotonic()-started>a.seconds+60) and not stopped:
                        stop=GUEST+'/stop-'+a.label
                        result=run(ssh+['sudo -n '+PY+' -B -c "import pathlib;pathlib.Path(\''+stop+'\').touch(exist_ok=False)"'],timeout=15)
                        record['graceful_stop_request']=result;stopped=True
                    time.sleep(1)
                record['remote']={'exit_code':child.returncode,'stdout_file':outpath.name,'stderr_file':errpath.name}
                record['host_monitor']=monitor;record['stopped_by_host']=stopped
            assert child.returncode==0,errpath.read_text(encoding='utf-8')
            body=json.loads(outpath.read_text(encoding='utf-8'));record['guest_result']=body
            assert not stopped and body.get('passed',True) and body.get('correct',True)
            if a.mode=='lifecycle':
                assert all(body[k]['exit_code']==0 and json.loads(body[k]['stdout'])['count']==128 for k in ['fork','threads']),'Lifecycle correctness failed'
        record['status']='passed'
    except Exception as error:
        record['status']='blocked' if 'gate' in str(error) else 'failed';record['error']=repr(error)
    finally:
        record['host_final']=gate.sample()
        if meter is not None:meter.close()
        with dest.open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
        assert json.loads(dest.read_text(encoding='utf-8'))==record
    result={'label':a.label,'status':record['status'],'error':record.get('error'),'host_available_gib':record['host_final']['available_bytes']/2**30}
    if 'remote' in record and a.action!='export-binary':result['output']=record['remote'].get('stdout','')[:3000]
    if 'guest_result' in record:
        b=record['guest_result'];result['guest_summary']={k:v for k,v in b.items() if k not in ['foreground','background','parameters','parent_before','events','samples','identity','before','after','allocated','workers','model']}
        if 'foreground' in b:result['foreground_summary']={k:v for k,v in b['foreground']['result'].items() if k not in ['events','identity']}
        if 'background' in b:result['background_blocks']=b['background']['result']['blocks']
        if b.get('model'):result['model_summary']={'exit_code':b['model']['exit_code'],'seconds':b['model']['end']-b['model']['start'],'bench':b['model'].get('bench')}
    print(json.dumps(result,ensure_ascii=True));return 0 if record['status']=='passed' else 1

if __name__=='__main__':raise SystemExit(main())
