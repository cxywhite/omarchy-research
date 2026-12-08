"""Bounded, new-file-only tests of existing kernel control mechanisms."""
from pathlib import Path
import fcntl, hashlib, json, os, subprocess, sys, threading, time, traceback

BASE=Path(__file__).resolve().parent
def cgdir():
    line=next(x for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0::'))
    return Path('/sys/fs/cgroup')/line[3:].lstrip('/')
def readcg(names):
    d=cgdir(); return {n:(d/n).read_text().strip() for n in names if (d/n).exists()}
def worker(mode, arg):
    os.sched_setaffinity(0,{5})
    if mode=='cpu':
        start_at,nice=arg.split(','); os.nice(int(nice))
        while time.time()<float(start_at): time.sleep(.005)
        t0=time.monotonic(); c0=time.process_time(); n=0
        while time.monotonic()-t0<4:
            for _ in range(2000): n+=1
        print(json.dumps({'cpu_s':time.process_time()-c0,'wall_s':time.monotonic()-t0,'nice':os.nice(0),'loops':n,'control':readcg(['cpu.max','cpu.weight'])}),flush=True)
    elif mode=='threads':
        stop=threading.Event(); threads=[]; errors=[]
        for i in range(8):
            try:
                t=threading.Thread(target=lambda:stop.wait(3));t.start();threads.append(t)
            except RuntimeError as e: errors.append(str(e));break
        observed=readcg(['pids.current','pids.max','pids.events'])
        task_count=len(list(Path('/proc/self/task').iterdir()))
        stop.set()
        for t in threads:t.join()
        print(json.dumps({'created_threads':len(threads),'process_threads':task_count,'errors':errors,'control':observed}),flush=True)
    elif mode=='memory':
        before=readcg(['memory.current','memory.events.local','memory.high','memory.max','memory.swap.max'])
        start=time.monotonic(); blocks=[]
        for _ in range(96):
            b=bytearray(1024*1024)
            for j in range(0,len(b),4096):b[j]=17
            blocks.append(b)
        after=readcg(['memory.current','memory.peak','memory.events.local','memory.high','memory.max','memory.swap.current'])
        print(json.dumps({'touched_mib':96,'elapsed_s':time.monotonic()-start,'before':before,'after':after}),flush=True)
    return

if len(sys.argv)>1:
    worker(sys.argv[1],sys.argv[2]);sys.exit(0)

runroot=BASE/'resource-fixtures-v2'
runroot.mkdir(exist_ok=False)
results=[];seq=0
def launch(mode,props,arg='0'):
    global seq
    seq+=1
    unit='omr2-20261204-'+str(os.getpid())+'-'+str(seq)
    args=['systemd-run','--user','--quiet','--wait','--pipe','--unit='+unit,'--slice=omarchy-research.slice','-p','RuntimeMaxSec=20','-p','MemoryMax=256M','-p','MemorySwapMax=0','-p','TasksMax=16']
    for k,v in props.items():args+=['-p',str(k)+'='+str(v)]
    args+=['python3','-B',str(Path(__file__).resolve()),mode,arg]
    p=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    p.test_unit=unit; p.release_soft_limit=props.get('MemoryHigh')=='48M'
    return p
def finish(p):
    soft_limit_observation=None
    if p.release_soft_limit:
        time.sleep(2)
        q=subprocess.run(['systemctl','--user','show',p.test_unit,'-p','ControlGroup','--value'],capture_output=True,text=True,timeout=4)
        c=Path('/sys/fs/cgroup')/q.stdout.strip().lstrip('/')
        if c.is_dir():
            soft_limit_observation={n:(c/n).read_text().strip() for n in ['memory.events.local','memory.current','memory.high','memory.pressure'] if (c/n).exists()}
        if p.poll() is None:
            release=subprocess.run(['systemctl','--user','set-property','--runtime',p.test_unit,'MemoryHigh=infinity'],capture_output=True,text=True,timeout=4)
            assert release.returncode==0,release.stderr
    out,err=p.communicate(timeout=25)
    obj={'rc':p.returncode,'stderr':err.strip(),'stdout':out.strip(),'soft_limit_observation':soft_limit_observation}
    try:obj['data']=json.loads(out.strip())
    except Exception:pass
    return obj
def record(kind,params,rows):
    result={'test':kind,'parameters':params,'runs':rows}
    results.append(result);print(json.dumps(result),flush=True)
try:
    mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
    if mem<768*1024:raise RuntimeError('Insufficient available memory for bounded fixtures')
    for quota in ['25%','50%','100%']:
        rows=[]
        for _ in range(3):rows.append(finish(launch('cpu',{'CPUQuota':quota},str(time.time()+1)+',0')))
        record('cpu-quota',{'quota':quota,'seconds':4,'replicates':3,'cpu_affinity':[5]},rows)
    for weights in [(100,100),(100,20)]:
        rows=[]
        for _ in range(3):
            start=str(time.time()+2)
            pair=[launch('cpu',{'CPUWeight':w},start+',0') for w in weights]
            rows.append([finish(p) for p in pair])
        record('sibling-cpu-weight',{'weights':weights,'seconds':4,'replicates':3},rows)
    rows=[]
    for _ in range(3):
        start=str(time.time()+2)
        pair=[launch('cpu',{'CPUWeight':100},start+','+str(n)) for n in [0,10]]
        rows.append([finish(p) for p in pair])
    record('nice-between-sibling-cgroups',{'nice':[0,10],'weights':[100,100],'replicates':3},rows)
    for limit in [6,16]:record('threads-and-tasksmax',{'TasksMax':limit},[finish(launch('threads',{'TasksMax':limit}))])
    for high in ['infinity','48M']:
        record('memory-high',{'MemoryHigh':high,'MemoryMax':'256M','touched_mib':96},[finish(launch('memory',{'MemoryHigh':high})) for _ in range(3)])
    source=runroot/'original.bin';clone=runroot/'reflink.bin';copied=runroot/'ordinary-copy.bin'
    data=os.urandom(8*1024*1024)
    with source.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    expected=hashlib.sha256(data).hexdigest()
    with source.open('rb') as src,clone.open('xb') as dst:fcntl.ioctl(dst.fileno(),0x40049409,src.fileno())
    with source.open('rb') as src,copied.open('xb') as dst:
        while chunk:=src.read(1024*1024):dst.write(chunk)
        dst.flush();os.fsync(dst.fileno())
    frag=subprocess.run(['filefrag','-v',str(source),str(clone),str(copied)],capture_output=True,text=True,timeout=10)
    before_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [source,clone,copied]}
    with clone.open('r+b') as f:f.write(b'CLONE-ONLY-EDIT!!');f.flush();os.fsync(f.fileno())
    after_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [source,clone,copied]}
    record('btrfs-reflink',{'bytes':len(data),'changed_clone_bytes':16},[{'before_hashes':before_hashes,'after_hashes':after_hashes,'source_unchanged':after_hashes[source.name]==expected,'ordinary_copy_unchanged':after_hashes[copied.name]==expected,'clone_changed':after_hashes[clone.name]!=expected,'filefrag_rc':frag.returncode,'filefrag':frag.stdout.replace(str(runroot),'FIXTURE')}])
except Exception as e:
    print(json.dumps({'error':str(e),'trace':traceback.format_exc()}),flush=True)
    raise
with (runroot/'results.json').open('x') as f:json.dump(results,f,indent=2)
print('RESOURCE_SUITE_COMPLETE',flush=True)
