"""Synthetic dump expansion, bounded buffers, and retained tmpfs/disk outputs."""
import argparse, hashlib, json, os, pathlib, resource, subprocess, sys, time
ROOT=pathlib.Path('/var/lib/community-system-tests-2026-12-04')
PY='/opt/cross-system-native311/bin/python3.11'
SELF=ROOT/'cs-expand-4g-v2.py'
SHM=pathlib.Path('/dev/shm/community-system-tests-2026-12-04')

def read(path):
    try:return pathlib.Path(path).read_text()
    except OSError as e:return str(e)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(65536),b''):h.update(block)
    return h.hexdigest()

def write_json(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,separators=(',',':'))

def identity():
    cg=read('/proc/self/cgroup').strip().split('::',1)[1]
    path=pathlib.Path('/sys/fs/cgroup')/cg.lstrip('/')
    return {'pid':os.getpid(),'cgroup':cg,'memory':{k:read(path/k) for k in ['memory.current','memory.peak','memory.stat','memory.events.local','memory.swap.current']},'meminfo':read('/proc/meminfo'),'pressure':read('/proc/pressure/memory')}

def prepare(mib):
    assert mib in [4,8,16]
    original=ROOT/'data'/('expansion-'+str(mib)+'m.bin');packed=original.with_suffix('.zst')
    if not original.exists():
        assert not packed.exists()
        block=bytes(range(256))*256
        with original.open('xb') as f:
            for _ in range(mib*16):f.write(block)
        with packed.open('xb') as f:
            r=subprocess.run(['zstd','-q','-1','-c',str(original)],stdout=f,stderr=subprocess.PIPE,timeout=20)
        assert r.returncode==0,r.stderr
    assert packed.is_file() and original.stat().st_size==mib*2**20
    return original,packed

def worker(label,kind,mib):
    assert label.replace('-','').isalnum();assert kind in ['tmpfs','disk']
    original,packed=prepare(mib)
    dest=(SHM if kind=='tmpfs' else ROOT/'data')/(label+'.bin')
    before=identity();start=time.monotonic()
    with dest.open('xb') as f:
        child=subprocess.Popen(['zstd','-q','-d','-c',str(packed)],stdout=f,stderr=subprocess.PIPE)
        stderr=child.communicate(timeout=30)[1]
        decoded=time.monotonic();f.flush();os.fsync(f.fileno());synced=time.monotonic()
    after=identity();ru=resource.getrusage(resource.RUSAGE_CHILDREN)
    expected=digest(original);actual=digest(dest)
    assert child.returncode==0 and expected==actual and dest.stat().st_size==mib*2**20
    retained=None
    if kind=='tmpfs':
        copy=ROOT/'data'/(label+'-persistent.bin')
        with dest.open('rb') as source,copy.open('xb') as target:
            for block in iter(lambda:source.read(65536),b''):target.write(block)
            target.flush();os.fsync(target.fileno())
        assert digest(copy)==actual;retained=str(copy)
    return {'label':label,'kind':kind,'mib':mib,'before':before,'after':after,'decode_s':decoded-start,'sync_s':synced-decoded,'decompressor_maxrss_kib':ru.ru_maxrss,'decompressor_cpu_s':ru.ru_utime+ru.ru_stime,'output_bytes':dest.stat().st_size,'sha256':actual,'persistent_copy':retained,'stderr':stderr.decode(),'correct':True}

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['expand','work','group']);p.add_argument('--label',required=True);p.add_argument('--seconds',type=int,default=16);p.add_argument('--count',type=int,default=1);p.add_argument('--weight',type=int,default=100);p.add_argument('--nice',type=int,default=0);p.add_argument('--kind',choices=['tmpfs','disk'],default='disk');a=p.parse_args()
    assert a.label.replace('-','').isalnum() and a.seconds in [4,8,16] and a.count in [1,2]
    if a.mode=='work':result=worker(a.label,a.kind,a.seconds)
    elif a.mode=='group':
        before=identity();workers=[]
        for i in range(a.count):
            workers.append(subprocess.Popen([PY,'-B',str(SELF),'work','--label',a.label+'-'+str(i),'--kind',a.kind,'--seconds',str(a.seconds)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
        samples=[]
        while any(c.poll() is None for c in workers):
            samples.append({'time':time.monotonic(),'identity':identity()});time.sleep(.01)
        records=[]
        for child in workers:
            out,err=child.communicate(timeout=1);assert child.returncode==0,err;records.append(json.loads(out))
        result={'label':a.label,'before':before,'after':identity(),'samples':samples,'workers':records,'correct':all(r['correct'] for r in records)}
    else:
        assert int(next(x.split()[1] for x in read('/proc/meminfo').splitlines() if x.startswith('MemAvailable:')))>=1536*1024
        assert not (ROOT/'results'/(a.label+'.json')).exists()
        if not SHM.exists():SHM.mkdir()
        fs=subprocess.run(['findmnt','-no','FSTYPE','-T',str(SHM)],capture_output=True,text=True,timeout=5)
        assert fs.returncode==0 and fs.stdout.strip()=='tmpfs'
        original,packed=prepare(a.seconds)
        args=['systemd-run','--quiet','--wait','--pipe','--unit=cs-'+a.label,'--slice=cscommunity20261204.slice','-p','MemoryMax=256M','-p','MemorySwapMax=0','-p','TasksMax=16','-p','CPUAffinity=2 3',PY,'-B',str(SELF),'group','--label',a.label,'--seconds',str(a.seconds),'--count',str(a.count),'--kind',a.kind]
        r=subprocess.run(args,capture_output=True,text=True,timeout=60)
        assert r.returncode==0,r.stderr
        result=json.loads(r.stdout);result['parameters']=vars(a);result['input']={'logical_bytes':original.stat().st_size,'compressed_bytes':packed.stat().st_size,'sha256':digest(original),'compressed_sha256':digest(packed)}
        result['zstd_version']=subprocess.run(['zstd','--version'],capture_output=True,text=True).stdout.strip()
        write_json(ROOT/'results'/(a.label+'.json'),result)
    print(json.dumps(result,separators=(',',':')))

if __name__=='__main__':main()
