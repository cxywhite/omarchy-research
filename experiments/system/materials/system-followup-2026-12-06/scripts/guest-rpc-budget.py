"""Send the same local RPC to a separately budgeted synthetic executor."""
import json
import subprocess
import sys

server_code=r'''
import json,os,socket,time
from pathlib import Path
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
assert int((cg/'memory.max').read_text())==256*1024*1024
assert int((cg/'memory.high').read_text())==int(os.environ['EXPECTED_HIGH'])*1024*1024
def stats():
 return dict(events={k:int(v) for k,v in (x.split() for x in (cg/'memory.events.local').read_text().splitlines())},
             psi={x.split()[0]:int(x.rsplit('total=',1)[1]) for x in (cg/'memory.pressure').read_text().splitlines()})
sock=socket.socket();sock.settimeout(10);sock.bind(('127.0.0.1',0));sock.listen(1)
print(sock.getsockname()[1],flush=True)
conn,_=sock.accept();conn.settimeout(10)
assert conn.recv(32)==b'allocate-64m'
before=stats();start=time.monotonic()
blocks=[bytearray(4*1024*1024) for _ in range(16)]
for i,b in enumerate(blocks):b[0]=i+1;b[-1]=100+i
after=stats()
data=dict(pid=os.getpid(),cgroup=str(cg),high=int((cg/'memory.high').read_text()),
          checksum=sum(b[0]+b[-1] for b in blocks),bytes_allocated=sum(map(len,blocks)),
          seconds=time.monotonic()-start,before=before,after=after)
assert after['events']['oom']==before['events']['oom']
conn.sendall((json.dumps(data)+'\n').encode());conn.close();sock.close()
'''
client_code=r'''
import json,os,socket,sys
from pathlib import Path
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
assert int((cg/'memory.max').read_text())==256*1024*1024
before=(cg/'memory.events.local').read_text()
sock=socket.create_connection(('127.0.0.1',int(sys.argv[1])),10)
sock.sendall(b'allocate-64m')
with sock.makefile('r') as f:reply=json.loads(f.readline())
sock.close()
print(json.dumps(dict(pid=os.getpid(),cgroup=str(cg),high=int((cg/'memory.high').read_text()),
                     events_before=before,events_after=(cg/'memory.events.local').read_text(),executor=reply)))
'''

def scope(high,code,args=()):
    return ['systemd-run','--user','--scope','-p',f'MemoryHigh={high}M','-p','MemoryMax=256M','-p','TasksMax=32',
            '--','/usr/bin/env',f'EXPECTED_HIGH={high}',sys.executable,'-B','-c',code,*args]
rows=[]
for n,(client_high,server_high) in enumerate([(48,256),(256,48)]):
    server=subprocess.Popen(scope(server_high,server_code),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    port=server.stdout.readline().strip()
    assert port.isdigit(),port
    client=subprocess.run(scope(client_high,client_code,[port]),capture_output=True,text=True,timeout=20)
    so,se=server.communicate(timeout=15)
    rows.append(dict(case=n,client_high=client_high,server_high=server_high,client_exit=client.returncode,
                     server_exit=server.returncode,stdout=client.stdout,client_stderr=client.stderr,server_stderr=se))
    assert client.returncode==server.returncode==0,(client.stderr,se)
    result=json.loads(client.stdout)
    assert result['executor']['checksum']==1856
    assert result['executor']['cgroup']!=result['cgroup']
print(json.dumps(rows))
