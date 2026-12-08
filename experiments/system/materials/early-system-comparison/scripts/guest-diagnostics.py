from pathlib import Path
import json, os, resource, subprocess, time
def cmd(args):
 p=subprocess.run(args,capture_output=True,text=True,timeout=15)
 return {'rc':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}
unit='omr-20261204-165139-33.service'
r={'test_unit':cmd(['systemctl','--user','show',unit,'-p','ActiveState','-p','SubState','-p','MemoryCurrent','-p','MemoryHigh','-p','ControlGroup','-p','Result'])}
if 'ActiveState=active' in r['test_unit']['stdout']:
 r['release_owned_test_soft_limit']=cmd(['systemctl','--user','set-property','--runtime',unit,'MemoryHigh=infinity'])
r['oomd']=cmd(['journalctl','-b','-u','systemd-oomd','--since','20 minutes ago','--no-pager','-o','cat'])
r['clocksource']=Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text().strip()
r['clockinfo']={k:str(time.get_clock_info(k)) for k in ['process_time','thread_time','monotonic']}
def counters():
 return {'process_time':time.process_time(),'thread_time':time.thread_time(),'rusage_user':resource.getrusage(resource.RUSAGE_SELF).ru_utime,'rusage_system':resource.getrusage(resource.RUSAGE_SELF).ru_stime,'schedstat':Path('/proc/self/schedstat').read_text().strip(),'stat':Path('/proc/self/stat').read_text().split(') ',1)[1].split()[:20],'sched':'\n'.join(x for x in Path('/proc/self/sched').read_text().splitlines() if any(k in x for k in ['sum_exec','vruntime','exec_start','burst','clock']))}
r['before']=counters();start=time.monotonic();n=0
while time.monotonic()-start<1:
 for _ in range(1000):n+=1
r['after']=counters();r['iterations']=n
r['remaining_tests']=cmd(['systemctl','--user','list-units','--no-legend','--plain','omr-20261204-*'])
r['current_cgroup']=Path('/proc/self/cgroup').read_text().strip()
print(json.dumps(r,indent=2))
