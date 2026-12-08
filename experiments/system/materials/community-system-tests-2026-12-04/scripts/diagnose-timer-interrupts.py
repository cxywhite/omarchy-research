"""Read guest timer state and compare bounded sleeps with host network stimuli."""
import argparse,base64,json,pathlib,subprocess,threading,time,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('label');a=p.parse_args()
assert a.label.replace('-','').isalnum();dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists()
port,user,alias=(22417,'wt',22407) if a.machine=='omarchy4g' else (22418,'lab',22408)
script=r'''
import json,os,pathlib,subprocess,sys,threading,time,statistics
def read(p):
 try:return pathlib.Path(p).read_text()
 except OSError as e:return str(e)
def cmd(v):
 p=subprocess.run(v,capture_output=True,text=True,timeout=10);return {'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
result={'cmdline':read('/proc/cmdline'),'clocksource':read('/sys/devices/system/clocksource/clocksource0/current_clocksource'),'interrupts_before':read('/proc/interrupts'),'stat_before':read('/proc/stat'),'schedstat_before':read('/proc/schedstat'),'timer_list':read('/proc/timer_list'),'units':cmd(['systemctl','list-units','cs-*','--state=running','--no-legend']),'cases':[]}
os.sched_setaffinity(0,{2,3})
received=[]
def drain():
 while sys.stdin.buffer.read(1):received.append(time.monotonic())
threading.Thread(target=drain,daemon=True).start()
for name in ['quiet','network','quiet-after']:
 print(json.dumps({'phase':name}),flush=True)
 before=read('/proc/interrupts');events=[];cpu=time.process_time()
 for _ in range(40):
  t=time.monotonic();time.sleep(.05);events.append(time.monotonic()-t)
 result['cases'].append({'phase':name,'events':events,'cpu_seconds':time.process_time()-cpu,'interrupts_before':before,'interrupts_after':read('/proc/interrupts')})
result.update({'received':received,'stat_after':read('/proc/stat'),'schedstat_after':read('/proc/schedstat')})
print(json.dumps({'result':result}),flush=True)
'''
ssh=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=[127.0.0.1]:'+str(alias),'-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1']
remote='sudo -n /opt/cross-system-native311/bin/python3.11 -B -c "import base64;exec(base64.b64decode(\''+base64.b64encode(script.encode()).decode()+'\'))"'
child=subprocess.Popen(ssh+[remote],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
state={'phase':'','stop':False};sent=[]
def feed():
 while not state['stop']:
  if state['phase']=='network':
   try:child.stdin.write(b'.');child.stdin.flush();sent.append(time.monotonic())
   except (OSError,ValueError):break
  time.sleep(.025)
thread=threading.Thread(target=feed,daemon=True);thread.start();lines=[];start=time.monotonic()
for line in child.stdout:
 v=json.loads(line);lines.append(v)
 if 'phase' in v:state['phase']=v['phase']
 if 'result' in v:break
state['stop']=True;thread.join(2);child.stdin.close();child.wait(timeout=15)
result={'machine':a.machine,'exit_code':child.returncode,'host_seconds':time.monotonic()-start,'sent':sent,'messages':lines,'stderr':child.stderr.read().decode('utf-8','replace')}
with dest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==result
for c in lines[-1]['result']['cases']:print(json.dumps({'phase':c['phase'],'median_ms':statistics.median(c['events'])*1000,'max_ms':max(c['events'])*1000,'cpu_seconds':c['cpu_seconds']}))
