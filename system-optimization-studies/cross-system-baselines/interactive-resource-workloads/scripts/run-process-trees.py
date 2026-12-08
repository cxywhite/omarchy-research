"""Run actual entry-point observations and preserve each tree separately."""
import argparse,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('label');a=p.parse_args()
assert a.label.replace('-','').isalnum();dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists()
port,user,alias=(22417,'wt',22407) if a.machine=='omarchy4g' else (22418,'lab',22408)
script=r'''
import hashlib,json,os,pathlib,shlex,subprocess,time
PY='/opt/cross-system-native311/bin/python3.11';SELF='/var/lib/community-system-tests-2026-12-04/cs-process-tree.py'
ROOT=pathlib.Path('/var/tmp/community-tree-2026-12-04');PREFIX=__PREFIX__;OMARCHY=__OMARCHY__
env=os.environ.copy();env['XDG_RUNTIME_DIR']='/run/user/1000';env['DBUS_SESSION_BUS_ADDRESS']='unix:path=/run/user/1000/bus'
probe=subprocess.run(['systemctl','--user','show-environment'],env=env,capture_output=True,text=True,timeout=10)
assert probe.returncode==0,probe.stderr
for line in probe.stdout.splitlines():
 if '=' in line:
  k,v=line.split('=',1)
  if k in ['WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE','DISPLAY','XDG_CURRENT_DESKTOP','XDG_SESSION_TYPE']:env[k]=v
assert not (ROOT/(PREFIX+'-complete.json')).exists()
commands=[];results={}
def call(args):
 r=subprocess.run(args,env=env,capture_output=True,text=True,timeout=30)
 commands.append({'args':args,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
 assert r.returncode==0,r.stderr
 return r
def read_result(label):
 path=ROOT/(label+'.json')
 for _ in range(60):
  if path.exists():
   try:return json.loads(path.read_text())
   except json.JSONDecodeError:pass
  time.sleep(.25)
 raise RuntimeError('No result from entry '+label)
for i in range(3):
 label=PREFIX+'-shell-'+str(i)
 call(['sh','-c',shlex.join([PY,'-B',SELF,'tree','--label',label])+'; :'])
 results[label]=read_result(label)
 label=PREFIX+'-group-'+str(i)
 call(['systemd-run','--user','--quiet','--wait','--pipe','--unit=cs-'+label,'-p','MemoryMax=96M','-p','MemorySwapMax=0','-p','CPUWeight=20','-p','TasksMax=16',PY,'-B',SELF,'tree','--label',label])
 results[label]=read_result(label)
 if OMARCHY:
  label=PREFIX+'-omarchy-'+str(i)
  call(['/usr/bin/omarchy-launch-tui','--app-id=org.omarchy.cs-tree-'+str(i),PY,'-B',SELF,'tree','--label',label])
  results[label]=read_result(label)
socket_label=PREFIX+'-socket';service_label=PREFIX+'-server'
server=subprocess.Popen(['systemd-run','--user','--quiet','--wait','--pipe','--unit=cs-'+service_label,'-p','MemoryMax=96M','-p','MemorySwapMax=0','-p','CPUWeight=20','-p','TasksMax=16','-p','RuntimeMaxSec=90',PY,'-B',SELF,'server','--label',service_label,'--socket-label',socket_label],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
for _ in range(60):
 if (ROOT/(socket_label+'.sock')).exists():break
 if server.poll() is not None:raise RuntimeError('Independent server exited before ready')
 time.sleep(.25)
else:raise RuntimeError('Independent server not ready')
for i in range(3):
 label=PREFIX+'-request-'+str(i)
 call([PY,'-B',SELF,'client','--label',label,'--socket-label',socket_label]);results[label]=read_result(label)
out,err=server.communicate(timeout=10);assert server.returncode==0,err
results[service_label]=json.loads(out)
result={'results':results,'commands':commands,'desktop':{k:env.get(k) for k in ['XDG_CURRENT_DESKTOP','XDG_SESSION_TYPE']},'passed':True}
if OMARCHY:
 result['launcher_sha256']=hashlib.sha256(pathlib.Path('/usr/bin/omarchy-launch-tui').read_bytes()).hexdigest()
with (ROOT/(PREFIX+'-complete.json')).open('x',encoding='utf-8') as f:json.dump(result,f)
print(json.dumps(result))
'''.replace('__PREFIX__',repr(a.label)).replace('__OMARCHY__',repr(a.machine=='omarchy4g'))
ssh=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=[127.0.0.1]:'+str(alias),'-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1','/opt/cross-system-native311/bin/python3.11 -B -']
r=subprocess.run(ssh,input=script.encode(),capture_output=True,timeout=180)
record={'machine':a.machine,'exit_code':r.returncode,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace')}
with dest.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==record
if r.returncode:print(json.dumps(record))
else:
 body=json.loads(record['stdout']);print(json.dumps({'machine':a.machine,'passed':body['passed'],'observations':len(body['results']),'desktop':body['desktop']}))
raise SystemExit(r.returncode)
