"""Bounded offline llama-bench with a sibling foreground group; preserve every result."""
import argparse,importlib.util,json,os,pathlib,resource,subprocess,sys,time
ROOT=pathlib.Path('/var/lib/community-system-tests-2026-12-04');PY='/opt/cross-system-native311/bin/python3.11'
spec=importlib.util.spec_from_file_location('fixture',ROOT/'cs-fixture-4g-v2.py');fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
p=argparse.ArgumentParser();p.add_argument('mode',choices=['inference','model']);p.add_argument('--label',required=True);p.add_argument('--seconds',type=int,default=120);p.add_argument('--count',type=int,default=1);p.add_argument('--weight',type=int,default=100);p.add_argument('--nice',type=int,default=0);p.add_argument('--kind',default='probe');p.add_argument('--start',type=float,default=0);a=p.parse_args()
assert a.label.replace('-','').isalnum() and a.count in [1,2,4] and a.weight in [20,100] and a.nice in [0,10]
def metrics():
 cg=pathlib.Path('/sys/fs/cgroup')/pathlib.Path('/proc/self/cgroup').read_text().strip().split('::')[1].lstrip('/')
 return {k:fixture.read(cg/k) for k in ['memory.current','memory.peak','memory.stat','memory.events','cpu.stat']}
if a.mode=='model':
 binary=ROOT/'llama-b11046';model='/opt/cross-system-assets/community-cpu-model-2026-12-04/qwen2.5-0.5b-instruct-q4-k-m.gguf'
 env=os.environ.copy();env['LD_LIBRARY_PATH']=str(binary)
 cmd=[str(binary/'llama-bench'),'--offline','-m',model,'-p','512','-n','64','-r','1','-t',str(a.count),'-ngl','0','-dev','none','-fa','off','-lm','mmap','-lzm','off','--poll','0','-b','512','-ub','128','-ctk','f16','-ctv','f16','-o','json']
 time.sleep(max(0,a.start-time.monotonic()));start=time.monotonic();before=metrics();ident=fixture.identity()
 out=ROOT/'results'/(a.label+'-model-stdout.txt');err=ROOT/'results'/(a.label+'-model-stderr.txt');assert not out.exists() and not err.exists()
 with out.open('xb') as stdout,err.open('xb') as stderr:
  child=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,env=env);sent=False;identities=[]
  while child.poll() is None:
   try:
    identities.append({'time':time.monotonic(),'nice':os.getpriority(os.PRIO_PROCESS,child.pid),'affinity':sorted(os.sched_getaffinity(child.pid)),'cgroup':fixture.read('/proc/'+str(child.pid)+'/cgroup'),'status':fixture.read('/proc/'+str(child.pid)+'/status')})
   except ProcessLookupError:pass
   if not sent and ((ROOT/('stop-'+a.label)).exists() or fixture.mem_available()<1024*2**20 or time.monotonic()-start>110):
    child.send_signal(__import__('signal').SIGINT);sent=True
   time.sleep(.2)
 end=time.monotonic();ru=resource.getrusage(resource.RUSAGE_CHILDREN)
 result={'args':cmd,'start':start,'end':end,'exit_code':child.returncode,'identity':ident,'child_identities':identities,'before':before,'after':metrics(),'stdout':out.read_text(),'stderr':err.read_text(),'child_maxrss_kib':ru.ru_maxrss,'child_cpu_seconds':ru.ru_utime+ru.ru_stime,'aborted':sent}
 result['bench']=json.loads(result['stdout']) if child.returncode==0 else None
 if child.returncode==0:
  assert {(v['n_prompt'],v['n_gen']) for v in result['bench']}=={(512,0),(0,64)}
  assert all(v['backends']=='CPU' and v['n_gpu_layers']==0 and v['n_threads']==a.count and len(v['samples_ns'])==1 and v['samples_ns'][0]>0 for v in result['bench'])
  assert identities and all(v['nice']==ident['nice'] and v['affinity']==[2,3] for v in identities)
else:
 assert fixture.mem_available()>=1792*2**20
 target=ROOT/'results'/(a.label+'.json');assert not target.exists()
 stop=ROOT/('stop-'+a.label);assert not stop.exists();start=time.monotonic()+2
 bg=fixture.unit_args('cs-'+a.label+'-model',a.weight,a.nice,'1024M')
 bg[bg.index(str(fixture.SELF))]=str(ROOT/'cs-inference.py')
 bg[bg.index('TasksMax=32')]='TasksMax=64'
 bg+=['model','--label',a.label,'--start',str(start),'--count',str(a.count)]
 fg=fixture.unit_args('cs-'+a.label+'-fg',100,0,'96M')+['probe','--label',a.label,'--start',str(start),'--seconds','120','--kind','probe']
 background=subprocess.Popen(bg,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 foreground=subprocess.Popen(fg,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 bout,berr=background.communicate(timeout=140)
 normal_stop=not stop.exists()
 if normal_stop:stop.touch(exist_ok=False)
 fout,ferr=foreground.communicate(timeout=15)
 b=json.loads(bout) if bout.strip() else None;f=json.loads(fout) if fout.strip() else None
 result={'parameters':vars(a),'model':b,'foreground':{'result':f,'exit_code':foreground.returncode,'stderr':ferr},'model_unit_exit':background.returncode,'model_unit_stderr':berr,'normal_stop':normal_stop}
 result['correct']=bool(background.returncode==0 and foreground.returncode==0 and b and b['exit_code']==0 and not b['aborted'] and f and f['correct'] and normal_stop)
 fixture.save(target,result)
print(json.dumps(result))
