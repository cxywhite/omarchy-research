"""Bounded guest allocation to verify host/guest pressure accounting."""
import argparse, json, os, pathlib, resource, subprocess, time
ROOT=pathlib.Path('/var/lib/community-system-tests-2026-12-04')
PY='/opt/cross-system-native311/bin/python3.11'

def sample():
    cg=pathlib.Path('/proc/self/cgroup').read_text().strip().split('::',1)[1]
    group=pathlib.Path('/sys/fs/cgroup')/cg.lstrip('/')
    return {'time':time.monotonic(),'meminfo':pathlib.Path('/proc/meminfo').read_text(),
            'vmstat':pathlib.Path('/proc/vmstat').read_text(),'pressure':pathlib.Path('/proc/pressure/memory').read_text(),
            'cgroup':cg,'cgroup_memory':{n:(group/n).read_text() for n in ['memory.current','memory.peak','memory.events','memory.stat']},
            'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['memory','worker']);p.add_argument('--label',required=True)
    p.add_argument('--seconds',type=int,default=5);p.add_argument('--count',type=int,default=0)
    p.add_argument('--weight',type=int,default=100);p.add_argument('--nice',type=int,default=0);p.add_argument('--kind',default='probe')
    a=p.parse_args();assert a.label.replace('-','').isalnum() and 1<=a.seconds<=10
    target=ROOT/'results'/(a.label+'.json');assert not target.exists()
    if a.mode=='memory':
        args=['systemd-run','--quiet','--wait','--pipe','--unit=cs-'+a.label,'--slice=cscommunity20261204.slice',
              '-p','MemoryMax=384M','-p','MemorySwapMax=0','-p','TasksMax=8','-p','CPUAffinity=2 3',
              PY,'-B',str(ROOT/'cs-memory-check.py'),'worker','--label',a.label,'--seconds',str(a.seconds)]
        r=subprocess.run(args,capture_output=True,text=True,timeout=30)
        assert r.returncode==0,r.stderr
        result=json.loads(r.stdout)
        with target.open('x',encoding='utf-8') as f:json.dump(result,f)
    else:
        before=sample();start=time.monotonic();data=bytearray(256*2**20)
        for i in range(0,len(data),4096):data[i]=123
        allocated=sample();records=[];stop=ROOT/('stop-'+a.label)
        for _ in range(a.seconds):
            records.append(sample())
            if stop.exists():break
            time.sleep(1)
        correct=len(data)==256*2**20 and all(data[i]==123 for i in range(0,len(data),4096))
        result={'label':a.label,'allocated_bytes':len(data),'allocation_seconds':allocated['time']-start,
                'before':before,'allocated':allocated,'samples':records,'correct':correct,'stopped':stop.exists()}
    print(json.dumps(result,separators=(',',':')))
if __name__=='__main__':main()
