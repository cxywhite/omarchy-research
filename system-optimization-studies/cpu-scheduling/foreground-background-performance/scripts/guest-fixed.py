import json,os,subprocess,sys,time
from pathlib import Path
os.sched_setaffinity(0,{0})
WORKER="\nimport json,os,resource,sys,time\nfrom pathlib import Path\nos.sched_setaffinity(0,{2})\ncg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')\nweight=int((cg/'cpu.weight').read_text());nice=os.getpriority(os.PRIO_PROCESS,0)\nassert weight==int(os.environ['WEIGHT']) and nice==int(os.environ['NICE'])\nprint(json.dumps(dict(pid=os.getpid(),cgroup=str(cg),weight=weight,nice=nice)),flush=True)\nstart=float(sys.stdin.readline());planned=start+2\nwhile time.monotonic()<planned:\n warm=1\n for _ in range(5000):warm=(1664525*warm+1013904223)&0xffffffff\nactual=time.monotonic();cpu_start=time.process_time();blocks=0;x=1;samples=[]\ntarget=int(os.environ['BLOCKS']);assert 1<=target<=300\nwhile blocks<target and time.monotonic()<planned+45:\n t0=time.monotonic()\n for _ in range(50000):x=(1664525*x+1013904223)&0xffffffff\n t1=time.monotonic();samples.append([t0,t1]);blocks+=1\nend=time.monotonic();cpu_end=time.process_time()\nprint(json.dumps(dict(pid=os.getpid(),blocks=blocks,target_blocks=target,completed=blocks==target,checksum=x,samples=samples,planned_start=planned,actual_start=actual,end=end,start_lateness_ms=(actual-planned)*1000,release_to_complete=end-planned,active_elapsed=end-actual,cpu_seconds=cpu_end-cpu_start)))\n"
MANAGER="\nimport json,os,subprocess,sys\nworker=sys.argv[1];settings=json.loads(sys.argv[2]);processes=[]\nfor setting in settings:\n env=dict(os.environ,WEIGHT=os.environ['GROUP_WEIGHT'],NICE=str(setting['nice']))\n p=subprocess.Popen(['/usr/bin/nice','-n',str(setting['nice']),sys.executable,'-B','-c',worker],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)\n processes.append((setting,p))\nids=[]\nfor setting,p in processes:\n item=json.loads(p.stdout.readline());item['role']=setting['role'];ids.append(item)\nprint(json.dumps(ids),flush=True);start=sys.stdin.readline()\nfor setting,p in processes:p.stdin.write(start);p.stdin.flush();p.stdin.close()\nresults=[]\nfor setting,p in processes:\n item=json.loads(p.stdout.readline());item['role']=setting['role'];results.append(item);p.wait(timeout=10);assert p.returncode==0,p.stderr.read()\nprint(json.dumps(results),flush=True)\n"
def expected_checksum(count):
    a,c=1664525,1013904223;ra,rc=1,0
    while count:
        if count&1:ra,rc=(a*ra)&0xffffffff,(a*rc+c)&0xffffffff
        a,c=(a*a)&0xffffffff,(a*c+c)&0xffffffff;count>>=1
    return (ra+rc)&0xffffffff

def snapshot(identities,planned):
    while time.monotonic()<planned:pass
    started=time.monotonic();tasks=[];groups={}
    for r in identities:
        tasks.append(dict(pid=r['pid'],time=time.monotonic(),schedstat=list(map(int,Path(f"/proc/{r['pid']}/schedstat").read_text().split()))))
        if r['cgroup'] not in groups:
            groups[r['cgroup']]=dict(pressure=(Path(r['cgroup'])/'cpu.pressure').read_text(),time=time.monotonic(),values={k:int(v) for k,v in (x.split() for x in (Path(r['cgroup'])/'cpu.stat').read_text().splitlines())})
    return dict(planned=planned,started=started,completed=time.monotonic(),tasks=tasks,groups=groups)

scenario=os.environ['SCENARIO'];mode=os.environ['MODE']
assert mode in ('window','fixed')
assert int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))>3*1024*1024
role=lambda name,nice:dict(role=name,nice=nice)
if scenario=='same0':layouts=[(100,[role('fg',0),role('bg0',0),role('bg1',0)])]
elif scenario=='same10':layouts=[(100,[role('fg',0),role('bg0',10),role('bg1',10)])]
elif scenario=='idle0':layouts=[(100,[role('solo',0)])]
elif scenario=='idle10':layouts=[(20,[role('solo',10)])]
else:
 weight,kind=scenario.split('-');weight=int(weight);assert weight in (20,100)
 settings={'equal0':(0,0),'mixed':(0,10),'equal10':(10,10)}[kind]
 layouts=[(100,[role('fg',0)]),(weight,[role('bg0',settings[0]),role('bg1',settings[1])])]
processes=[];identities=[]
for group_weight,children in layouts:
 cmd=['systemd-run','--user','--scope','-p',f'CPUWeight={group_weight}','-p','MemoryMax=128M','-p','TasksMax=16','--','/usr/bin/env',f'GROUP_WEIGHT={group_weight}',sys.executable,'-B','-c',MANAGER,WORKER,json.dumps(children)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 identities.extend(json.loads(p.stdout.readline()));processes.append(p)
assert len({str(Path(r['cgroup']).parent) for r in identities})==1
ancestors={}
for r in identities:
 cg=Path(r['cgroup']);base=Path('/sys/fs/cgroup')
 while True:
  ancestors[str(cg)]={f:(cg/f).read_text() for f in ('cpu.max','cpu.weight') if (cg/f).exists()}
  if (cg/'cpu.max').exists():assert (cg/'cpu.max').read_text().startswith('max ')
  if cg==base:break
  cg=cg.parent
start=time.monotonic()+.2
for p in processes:p.stdin.write(str(start)+'\n');p.stdin.flush();p.stdin.close()
before=after=None
if mode=='window':before=snapshot(identities,start+2);after=snapshot(identities,start+10)
results=[]
for p in processes:
 results.extend(json.loads(p.stdout.readline()));p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
for r in results:assert r['checksum']==expected_checksum(r['blocks']*50000)
print(json.dumps(dict(scenario=scenario,mode=mode,kernel=os.uname().release,schedstats_enabled=Path('/proc/sys/kernel/sched_schedstats').read_text().strip(),ancestors=ancestors,identities=identities,before=before,after=after,work=results)))
