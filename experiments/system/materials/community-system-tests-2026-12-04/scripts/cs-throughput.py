"""Continuous same-parent CPU-share control, independent of periodic probe wakeups."""
import argparse,importlib.util,json,pathlib,subprocess,time
ROOT=pathlib.Path('/var/lib/community-system-tests-2026-12-04');spec=importlib.util.spec_from_file_location('fixture',ROOT/'cs-fixture-4g-v2.py');fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
p=argparse.ArgumentParser();p.add_argument('mode',choices=['throughput','worker']);p.add_argument('--label',required=True);p.add_argument('--seconds',type=int,default=15);p.add_argument('--count',type=int,default=4);p.add_argument('--weight',type=int,default=100);p.add_argument('--nice',type=int,default=0);p.add_argument('--kind',default='probe');p.add_argument('--start',type=float,default=0);a=p.parse_args()
assert a.label.replace('-','').isalnum() and a.seconds in [5,15] and a.count in [1,2,4] and a.weight in [20,100] and a.nice==0
stop=ROOT/('stop-'+a.label)
if a.mode=='worker':result=fixture.background(a.start,a.seconds,a.count,False,stop)
else:
 target=ROOT/'results'/(a.label+'.json');assert not target.exists() and fixture.mem_available()>=1536*2**20
 start=time.monotonic()+2;cases=[]
 for role,count,weight in [('background',4,a.weight),('foreground',2,100)]:
  cmd=fixture.unit_args('cs-'+a.label+'-'+role,weight,0,'128M');cmd[cmd.index(str(fixture.SELF))]=str(ROOT/'cs-throughput.py')
  cmd+=['worker','--label',a.label,'--seconds',str(a.seconds),'--start',str(start),'--count',str(count)]
  cases.append((role,subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)))
 result={'parameters':vars(a),'start':start,'kernel':__import__('os').uname().release}
 for role,child in cases:
  out,err=child.communicate(timeout=a.seconds+20);result[role]={'exit_code':child.returncode,'stderr':err,'result':json.loads(out) if out.strip() else None}
 result['correct']=all(result[role]['exit_code']==0 and result[role]['result']['correct'] for role,child in cases) and not stop.exists()
 fixture.save(target,result)
print(json.dumps(result))
