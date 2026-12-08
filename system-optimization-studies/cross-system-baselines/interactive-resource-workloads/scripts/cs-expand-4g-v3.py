"""Measure bounded expansion; archive tmpfs outputs after the measured cgroup exits."""
import argparse,concurrent.futures,hashlib,json,os,pathlib,resource,subprocess,time
ROOT=pathlib.Path('/var/lib/community-system-tests-2026-12-04')
PY='/opt/cross-system-native311/bin/python3.11'
SELF=ROOT/'cs-expand-4g-v3.py'
SHM=pathlib.Path('/dev/shm/community-system-tests-2026-12-04')

def read(path):return pathlib.Path(path).read_text()
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(65536),b''):h.update(block)
 return h.hexdigest()
def identity():
 cg=read('/proc/self/cgroup').strip().split('::',1)[1];base=pathlib.Path('/sys/fs/cgroup')/cg.lstrip('/')
 return {'pid':os.getpid(),'cgroup':cg,'memory':{k:read(base/k) for k in ['memory.current','memory.peak','memory.stat','memory.events.local','memory.swap.current']},'meminfo':read('/proc/meminfo'),'pressure':read('/proc/pressure/memory')}
def prepare(mib):
 assert mib in [8,16];original=ROOT/'data'/('expansion-'+str(mib)+'m.bin');packed=original.with_suffix('.zst')
 if not original.exists():
  assert not packed.exists();block=bytes(range(256))*256
  with original.open('xb') as f:
   for _ in range(mib*16):f.write(block)
  with packed.open('xb') as f:r=subprocess.run(['zstd','-q','-1','-c',str(original)],stdout=f,stderr=subprocess.PIPE,timeout=20)
  assert r.returncode==0,r.stderr
 assert packed.is_file() and original.stat().st_size==mib*2**20
 return original,packed
def worker(a):
 original,packed=prepare(a.seconds);dest=(SHM if a.kind=='tmpfs' else ROOT/'data')/(a.label+'.bin')
 before=identity();usage0=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.monotonic()
 with dest.open('xb') as f:
  r=subprocess.run(['zstd','-q','-d','-c',str(packed)],stdout=f,stderr=subprocess.PIPE,timeout=30)
  decoded=time.monotonic();f.flush();os.fsync(f.fileno());synced=time.monotonic()
 after=identity();usage=resource.getrusage(resource.RUSAGE_CHILDREN)
 actual=digest(dest);assert r.returncode==0 and actual==digest(original) and dest.stat().st_size==a.seconds*2**20
 return {'label':a.label,'kind':a.kind,'mib':a.seconds,'before':before,'after':after,'decode_s':decoded-start,'sync_s':synced-decoded,
         'decompressor_maxrss_kib':usage.ru_maxrss,'decompressor_cpu_s':usage.ru_utime+usage.ru_stime-usage0.ru_utime-usage0.ru_stime,
         'output_bytes':dest.stat().st_size,'output':str(dest),'sha256':actual,'correct':True}
def group(a):
 before=identity();workers=[]
 for i in range(a.count):
  workers.append(subprocess.Popen([PY,'-B',str(SELF),'work','--label',a.label+'-'+str(i),'--kind',a.kind,'--seconds',str(a.seconds)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
 samples=[];records=[]
 # Drain both pipes concurrently. Waiting for process exit before draining can deadlock.
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.count) as pool:
  futures=[pool.submit(c.communicate,timeout=45) for c in workers]
  while not all(f.done() for f in futures):
   samples.append({'time':time.monotonic(),'identity':identity()});time.sleep(.01)
  for child,future in zip(workers,futures):
   out,err=future.result();assert child.returncode==0,err;records.append(json.loads(out))
 return {'label':a.label,'before':before,'after':identity(),'samples':samples,'workers':records,'correct':all(x['correct'] for x in records)}
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['expand','work','group']);p.add_argument('--label',required=True)
 p.add_argument('--seconds',type=int,default=16);p.add_argument('--count',type=int,default=1);p.add_argument('--weight',type=int,default=100);p.add_argument('--nice',type=int,default=0);p.add_argument('--kind',choices=['tmpfs','disk'],default='disk');a=p.parse_args()
 assert a.label.replace('-','').isalnum() and a.seconds in [8,16] and a.count in [1,2]
 if a.mode=='work':result=worker(a)
 elif a.mode=='group':result=group(a)
 else:
  target=ROOT/'results'/(a.label+'.json');assert not target.exists()
  assert int(next(x.split()[1] for x in read('/proc/meminfo').splitlines() if x.startswith('MemAvailable:')))>=1536*1024
  if not SHM.exists():SHM.mkdir()
  fs=subprocess.run(['findmnt','-no','FSTYPE','-T',str(SHM)],capture_output=True,text=True,timeout=5);assert fs.returncode==0 and fs.stdout.strip()=='tmpfs'
  original,packed=prepare(a.seconds)
  cmd=['systemd-run','--quiet','--wait','--pipe','--unit=cs-'+a.label,'--slice=cscommunity20261204.slice','-p','MemoryMax=256M','-p','MemorySwapMax=0','-p','TasksMax=16','-p','RuntimeMaxSec=60','-p','CPUAffinity=2 3',PY,'-B',str(SELF),'group','--label',a.label,'--seconds',str(a.seconds),'--count',str(a.count),'--kind',a.kind]
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=75);assert r.returncode==0,r.stderr;result=json.loads(r.stdout)
  result['parameters']=vars(a);result['input']={'logical_bytes':original.stat().st_size,'compressed_bytes':packed.stat().st_size,'sha256':digest(original),'compressed_sha256':digest(packed)}
  result['zstd_version']=subprocess.check_output(['zstd','--version'],text=True).strip()
  result['archival']=[]
  # Archive after the measured resource group has completed, so its peak excludes this extra copy.
  if a.kind=='tmpfs':
   for row in result['workers']:
    source=pathlib.Path(row['output']);assert source.parent==SHM
    target_copy=ROOT/'data'/(row['label']+'-persistent.bin');start=time.monotonic()
    with source.open('rb') as src,target_copy.open('xb') as dst:
     for block in iter(lambda:src.read(65536),b''):dst.write(block)
     dst.flush();os.fsync(dst.fileno())
    assert digest(target_copy)==row['sha256']
    result['archival'].append({'path':str(target_copy),'bytes':target_copy.stat().st_size,'seconds':time.monotonic()-start,'sha256':row['sha256']})
  with target.open('x',encoding='utf-8') as f:json.dump(result,f,separators=(',',':'))
 print(json.dumps(result,separators=(',',':')))
if __name__=='__main__':main()
