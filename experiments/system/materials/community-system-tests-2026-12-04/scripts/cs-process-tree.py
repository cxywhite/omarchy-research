"""Observe inherited and independent execution groups using synthetic local tools."""
import argparse,json,os,pathlib,socket,subprocess,time
PY='/opt/cross-system-native311/bin/python3.11'
SELF='/var/lib/community-system-tests-2026-12-04/cs-process-tree.py'
ROOT=pathlib.Path('/var/tmp/community-tree-2026-12-04')

def identity(pid=None):
 pid=os.getpid() if pid is None else pid;base=pathlib.Path('/proc')/str(pid)
 raw=(base/'stat').read_text();f=raw[raw.rindex(')')+2:].split();cg=(base/'cgroup').read_text().strip().split('::',1)[1]
 parent=pathlib.Path('/sys/fs/cgroup')/cg.lstrip('/');controls=[]
 while parent.is_relative_to('/sys/fs/cgroup'):
  values={}
  for k in ['cpu.weight','cpu.max','memory.max','memory.swap.max','pids.max']:
   p=parent/k
   if p.exists():values[k]=p.read_text().strip()
  controls.append({'group':'/'+str(parent.relative_to('/sys/fs/cgroup')),'values':values})
  if parent==pathlib.Path('/sys/fs/cgroup'):break
  parent=parent.parent
 return {'pid':pid,'ppid':int(f[1]),'start_ticks':int(f[19]),'comm':(base/'comm').read_text().strip(),'cgroup':cg,'ancestors':controls,'affinity':sorted(os.sched_getaffinity(pid))}

def tree():
 parent=identity();children=[]
 for _ in range(2):
  r=subprocess.run([PY,'-B',SELF,'identity'],capture_output=True,text=True,timeout=10);assert r.returncode==0,r.stderr;children.append(json.loads(r.stdout))
 return {'parent':parent,'children':children,'all_children_inherit':all(x['cgroup']==parent['cgroup'] for x in children)}

def save(label,result):
 assert label.replace('-','').isalnum()
 if not ROOT.exists():ROOT.mkdir(mode=0o700)
 with (ROOT/(label+'.json')).open('x',encoding='utf-8') as f:json.dump(result,f,separators=(',',':'))

def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['identity','tree','server','client']);p.add_argument('--label',default='none');p.add_argument('--socket-label',default='service');a=p.parse_args()
 assert a.label.replace('-','').isalnum() and a.socket_label.replace('-','').isalnum()
 if not ROOT.exists():ROOT.mkdir(mode=0o700)
 if a.mode=='identity':result=identity()
 elif a.mode=='tree':result=tree();save(a.label,result)
 else:
  sockpath=ROOT/(a.socket_label+'.sock');assert len(str(sockpath))<108
  if a.mode=='server':
   assert not sockpath.exists();records=[]
   with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
    server.bind(str(sockpath));server.listen(1);server.settimeout(45)
    for _ in range(3):
     connection,_=server.accept()
     with connection:
      connection.settimeout(10);request=json.loads(connection.recv(4096));assert request=={'operation':'tree'}
      row=tree();records.append(row);connection.sendall((json.dumps(row)+'\n').encode())
   result={'service_identity':identity(),'requests':records};save(a.label,result)
  else:
   caller=identity()
   with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
    client.settimeout(15);client.connect(str(sockpath));client.sendall(b'{"operation":"tree"}')
    data=b''
    while not data.endswith(b'\n'):
     block=client.recv(65536);assert block;data+=block;assert len(data)<2**20
   result={'caller':caller,'executor':json.loads(data)};save(a.label,result)
 print(json.dumps(result,separators=(',',':')))
if __name__=='__main__':main()
