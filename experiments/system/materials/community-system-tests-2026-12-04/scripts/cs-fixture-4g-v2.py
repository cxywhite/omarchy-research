"""Bounded, isolated guest fixtures. Every output has an exclusive new name."""
import argparse, ctypes, hashlib, json, math, os, pathlib, resource, selectors, socket, statistics, subprocess, sys, time
ROOT=pathlib.Path('/var/lib/community-system-tests-2026-12-04')
PY='/opt/cross-system-native311/bin/python3.11'
SELF=ROOT/'cs-fixture-4g-v2.py'
WORKER=ROOT/'cs-worker'
SLICE='cscommunity20261204.slice'

def read(path):
    try:return pathlib.Path(path).read_text()
    except OSError as e:return str(e)

def save(path,value):
    assert path.resolve().is_relative_to(ROOT.resolve()) or path.parent.parent==pathlib.Path('/dev/shm')
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,separators=(',',':'))

def command(args,timeout=20):
    r=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    return {'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}

def mem_available():
    return int(next(x.split()[1] for x in read('/proc/meminfo').splitlines() if x.startswith('MemAvailable:')))*1024

def identity():
    cg=read('/proc/self/cgroup').strip().split('::',1)[1]
    base=pathlib.Path('/sys/fs/cgroup')/cg.lstrip('/')
    return {'pid':os.getpid(),'ppid':os.getppid(),'comm':read('/proc/self/comm').strip(),'cgroup':cg,'affinity':sorted(os.sched_getaffinity(0)),'nice':os.getpriority(os.PRIO_PROCESS,0),'controls':{k:read(base/k).strip() for k in ['cpu.weight','cpu.max','memory.max','memory.swap.max','pids.max','memory.current','memory.peak','memory.stat','cpu.stat','cgroup.controllers']},'stat':read('/proc/self/stat')}

def unit_args(name,weight=100,nice=0,memory='128M'):
    return ['systemd-run','--quiet','--wait','--pipe','--unit='+name,'--slice='+SLICE,'-p','CPUWeight='+str(weight),'-p','Nice='+str(nice),'-p','MemoryMax='+memory,'-p','MemorySwapMax=0','-p','TasksMax=32','-p','CPUAffinity=2 3','-p','NoNewPrivileges=yes',PY,'-B',str(SELF)]

def probe(start,seconds,kind,stop):
    events=[];period=.05 if kind=='probe' else 1.;missed=0;seq=0;end=start+seconds
    before=identity();usage_before=resource.getrusage(resource.RUSAGE_SELF)
    while start+seq*period<end:
        if stop.exists() or mem_available()<1*2**30:break
        planned=start+seq*period
        time.sleep(max(0,planned-time.monotonic()))
        actual=time.monotonic()
        if actual>=end:break
        if actual-planned>=period:
            skip=int((actual-planned)//period);seq+=skip;missed+=skip;planned=start+seq*period
        ok=True
        if kind=='probe':
            for _ in range(4):hashlib.sha256(b'x'*65536).digest()
        else:
            r=command([str(WORKER),'search',str(ROOT/'log-input.bin')],timeout=5)
            v=json.loads(r['stdout']) if r['exit_code']==0 else {}
            ok=r['exit_code']==0 and v.get('bytes')==16*2**20 and v.get('matches')==4096
        finish=time.monotonic();events.append({'sequence':seq,'planned':planned,'start':actual,'end':finish,'ok':ok});seq+=1
    lat=sorted((e['end']-e['planned'])*1000 for e in events)
    pct=lambda p:lat[max(0,math.ceil(p*len(lat))-1)] if lat else None
    ru=resource.getrusage(resource.RUSAGE_SELF)
    return {'identity':before,'events':events,'missed':missed,'planned_count':int(seconds/period),'completed':len(events),'p50_ms':pct(.5),'p95_ms':pct(.95),'p99_ms':pct(.99),'over_ms':{str(k):sum(v>k for v in lat) for k in [50,100,250]},'cpu_seconds':ru.ru_utime+ru.ru_stime-usage_before.ru_utime-usage_before.ru_stime,'nvcsw':ru.ru_nvcsw-usage_before.ru_nvcsw,'nivcsw':ru.ru_nivcsw-usage_before.ru_nivcsw,'correct':bool(events) and all(e['ok'] for e in events),'stopped':stop.exists() or mem_available()<1*2**30}

def background(start,seconds,count,burst,stop):
    before=identity();children=[subprocess.Popen([str(WORKER),'busy',str(start),str(seconds),str(int(burst)),str(stop)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(count)]
    results=[]
    for p in children:
        out,err=p.communicate(timeout=seconds+8)
        results.append({'exit_code':p.returncode,'result':json.loads(out) if out.strip() else None,'stderr':err})
    return {'identity':before,'workers':results,'blocks':sum(r['result']['blocks'] for r in results if r['result']),'correct':all(r['exit_code']==0 for r in results)}

def cpu(args):
    label=args.label;target=ROOT/'results'/(label+'.json');assert not target.exists()
    assert 0<args.seconds<=60 and args.count in [0,2,4]
    assert mem_available()>=1536*2**20
    stop=ROOT/('stop-'+label);start=time.monotonic()+2
    cases=[]
    if args.count:
        bg=unit_args('cs-'+label+'-bg',args.weight,args.nice,'256M')+['background','--label',label,'--start',str(start),'--seconds',str(args.seconds),'--count',str(args.count)]
        if args.burst:bg+=['--burst']
        cases.append(('background',subprocess.Popen(bg,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)))
    fg=unit_args('cs-'+label+'-fg',100,0,'96M')+['probe','--label',label,'--start',str(start),'--seconds',str(args.seconds),'--kind',args.kind]
    cases.append(('foreground',subprocess.Popen(fg,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)))
    result={'label':label,'parameters':vars(args),'started_monotonic':start,'kernel':os.uname().release,'worker_sha256':hashlib.sha256(WORKER.read_bytes()).hexdigest(),'memory_before':mem_available(),'parent_before':command(['systemctl','show',SLICE,'-p','CPUWeight','-p','CPUQuotaPerSecUSec','-p','AllowedCPUs','-p','MemoryMax','-p','ManagedOOMMemoryPressure'])}
    for key,p in cases:
        out,err=p.communicate(timeout=args.seconds+20)
        result[key]={'exit_code':p.returncode,'stderr':err,'result':json.loads(out) if out.strip() else None}
    result['memory_after']=mem_available();result['passed']=all(result[k]['exit_code']==0 and result[k]['result']['correct'] for k,p in cases)
    save(target,result);return result

def tree():
    parent=identity();children=[]
    for _ in range(2):
        p=subprocess.Popen([PY,'-B',str(SELF),'identity'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        out,err=p.communicate(timeout=5);children.append(json.loads(out));assert p.returncode==0
    return {'parent':parent,'children':children,'same_group':all(x['cgroup']==parent['cgroup'] for x in children)}

def process_snapshot():
    result={}
    for p in pathlib.Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            raw=(p/'stat').read_text();i=raw.rindex(')');fields=raw[i+2:].split();status=(p/'status').read_text()
            vals=dict(line.split(':',1) for line in status.splitlines() if ':' in line)
            result[p.name]={'comm':raw[raw.index('(')+1:i],'start':int(fields[19]),'ticks':int(fields[11])+int(fields[12]),'rss_pages':int(fields[21]),'voluntary':int(vals.get('voluntary_ctxt_switches','0')),'involuntary':int(vals.get('nonvoluntary_ctxt_switches','0')),'io':read(p/'io')}
        except (OSError,ValueError,IndexError):pass
    return result

def activity(args):
    target=ROOT/'results'/(args.label+'.json');assert not target.exists()
    assert 1<=args.seconds<=180
    stop=ROOT/('stop-'+args.label)
    samples=[]
    for _ in range(int(args.seconds)+1):
        samples.append({'time':time.monotonic(),'memory':read('/proc/meminfo'),'stat':read('/proc/stat'),'processes':process_snapshot(),'pressure':{k:read('/proc/pressure/'+k) for k in ['cpu','memory','io']}})
        if stop.exists():break
        time.sleep(1)
    result={'label':args.label,'kernel':os.uname().release,'sessions':command(['loginctl','list-sessions','--no-legend']),'samples':samples}
    save(target,result);return {'label':args.label,'samples':len(samples),'file':str(target)}

def mechanism(args):
    # Identical events; polling checks a pipe, event mode blocks in select.
    assert 1<=args.seconds<=30
    r,w=os.pipe();os.set_blocking(r,False);start=time.monotonic()+.2;period=.2;total=int(args.seconds/period)
    child=os.fork()
    if child==0:
        os.close(r)
        for i in range(total):
            time.sleep(max(0,start+i*period-time.monotonic()));os.write(w,(json.dumps({'i':i,'sent':time.monotonic()})+'\n').encode())
        os.close(w);os._exit(0)
    os.close(w);records=[];pending=b'';checks=0;ru0=resource.getrusage(resource.RUSAGE_SELF);t0=time.monotonic()
    sel=selectors.DefaultSelector();sel.register(r,selectors.EVENT_READ)
    while time.monotonic()<start+args.seconds+2 and len(records)<total:
        if args.kind=='poll':time.sleep(.01)
        else:sel.select(.5)
        checks+=1
        try:b=os.read(r,65536)
        except BlockingIOError:continue
        if not b:break
        pending+=b
        while b'\n' in pending:
            line,pending=pending.split(b'\n',1);event=json.loads(line);event['received']=time.monotonic();records.append(event)
    os.close(r);os.waitpid(child,0);ru=resource.getrusage(resource.RUSAGE_SELF)
    result={'kind':args.kind,'events':records,'expected':total,'checks':checks,'seconds':time.monotonic()-t0,'cpu_seconds':ru.ru_utime+ru.ru_stime-ru0.ru_utime-ru0.ru_stime,'nvcsw':ru.ru_nvcsw-ru0.ru_nvcsw,'correct':[r['i'] for r in records]==list(range(total))}
    save(ROOT/'results'/(args.label+'.json'),result);return result

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['identity','tree','cpu','probe','background','activity','mechanism','lifecycle'])
    p.add_argument('--label',default='none');p.add_argument('--start',type=float,default=0);p.add_argument('--seconds',type=float,default=30);p.add_argument('--count',type=int,default=0);p.add_argument('--burst',action='store_true');p.add_argument('--weight',type=int,default=100);p.add_argument('--nice',type=int,default=0);p.add_argument('--kind',default='probe');a=p.parse_args()
    assert a.label.replace('-','').isalnum()
    if a.mode=='identity':result=identity()
    elif a.mode=='tree':result=tree()
    elif a.mode=='cpu':result=cpu(a)
    elif a.mode=='probe':result=probe(a.start,a.seconds,a.kind,ROOT/('stop-'+a.label))
    elif a.mode=='background':result=background(a.start,a.seconds,a.count,a.burst,ROOT/('stop-'+a.label))
    elif a.mode=='activity':result=activity(a)
    elif a.mode=='mechanism':result=mechanism(a)
    else:
        result={'fork':command([str(WORKER),'fork','128']),'threads':command([str(WORKER),'threads','128']),'identity':identity()};save(ROOT/'results'/(a.label+'.json'),result)
    print(json.dumps(result,separators=(',',':')))

if __name__=='__main__':main()
