SOURCE_B64='IyEvYmluL2Jhc2gKCiMgb21hcmNoeTpzdW1tYXJ5PVJ1biBhIHBhY21hbiB0cmFuc2FjdGlvbiBmb3IgdGhlIE9tYXJjaHkgdXBkYXRlIGZsb3csIHNoaWVsZGVkIGZyb20gZGVza3RvcCBzZXNzaW9uIHRlYXJkb3duLgojIG9tYXJjaHk6YXJncz08cGFjbWFuLWFyZ3M+CiMgb21hcmNoeTpoaWRkZW49dHJ1ZQojIG9tYXJjaHk6cmVxdWlyZXMtc3Vkbz10cnVlCgojIFVwZ3JhZGluZyBzeXN0ZW1kIHJ1bnMgaXRzIHBvc3RfdXBncmFkZSBzY3JpcHRsZXQgbWlkLXRyYW5zYWN0aW9uLCB3aGljaAojIHJlZXhlY3MgYm90aCB0aGUgc3lzdGVtIG1hbmFnZXIgYW5kIGV2ZXJ5IHVzZXIgbWFuYWdlci4gQSBwYWNtYW4gcnVubmluZwojIGluc2lkZSBhIHVzZXItc2Vzc2lvbiBzY29wZSBjYW4gYmUgU0lHS0lMTGVkIGJ5IHRoYXQgcmVleGVjLCBhYmFuZG9uaW5nIHRoZQojIHRyYW5zYWN0aW9uIGhhbGZ3YXkuIFJlZ2lzdGVyaW5nIHRoZSB0cmFuc2FjdGlvbiBhcyBhIFBJRCAxIHNjb3BlIGtlZXBzIGl0CiMgb3V0IG9mIHRoZSB1c2VyIG1hbmFnZXIncyBjZ3JvdXBzIGVudGlyZWx5LCBhbmQgc3lzdGVtIHNjb3BlcyBzdXJ2aXZlIHRoZQojIHN5c3RlbSBtYW5hZ2VyJ3Mgb3duIHJlZXhlYy4Kc2NvcGU9KCkKaWYgW1sgLWQgL3J1bi9zeXN0ZW1kL3N5c3RlbSAmJiAhIC1MIC9ydW4vc3lzdGVtZC9zeXN0ZW0gXV07IHRoZW4KICBzY29wZT0oc3lzdGVtZC1ydW4gLS1zY29wZSAtLXF1aWV0IC0tY29sbGVjdCkKZmkKCiMgTENfQUxMIHBhc3NlcyB0aHJvdWdoIHNvIGNhbGxlcnMgdGhhdCBwYXJzZSBwYWNtYW4ncyBzdGRlcnIgY2FuIHBpbiB0aGUgbG9jYWxlLgplbnZfYXJncz0oT01BUkNIWV9VUERBVEVfUEFDTUFOPTEpCmlmIFtbIC1uICR7TENfQUxMOi19IF1dOyB0aGVuCiAgZW52X2FyZ3MrPShMQ19BTEw9IiRMQ19BTEwiKQpmaQoKZXhlYyBzdWRvIGVudiAiJHtlbnZfYXJnc1tAXX0iICIke3Njb3BlW0BdfSIgcGFjbWFuICIkQCIK'
ORIGINAL_SHA='ce6ddd4b08c5c7e310f340316c12fd99c764d0dfe519437ff7a61a11c1aea5f2'
NORMALIZED_SHA='024f9161ad2a1bcab982e11dae1f356820627d1f9dd7a4c232ac716a20100d93'

import base64,hashlib,json,os,stat,subprocess
from pathlib import Path
root=Path('/var/tmp/omarchy-night-wrapper-20261207-01');assert not root.exists();root.mkdir(mode=0o700)
def write(path,data,mode=0o600):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,mode)
 with os.fdopen(fd,'wb') as f:f.write(data)
source=root/'original-wrapper.sh';write(source,base64.b64decode(SOURCE_B64))
assert hashlib.sha256(source.read_bytes()).hexdigest()==NORMALIZED_SHA
stub=root/'sudo';write(stub,b'#!/usr/bin/python\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\n',0o700)
assert stat.S_IMODE(stub.stat().st_mode)==0o700
assert Path('/run/systemd/system').is_dir() and not Path('/run/systemd/system').is_symlink()
env=dict(os.environ,PATH=str(root)+':/usr/bin:/bin');env.pop('LC_ALL',None)
probe=subprocess.run(['/usr/bin/bash','--noprofile','--norc','-c','command -v sudo'],capture_output=True,text=True,env=env,timeout=5)
assert probe.returncode==0 and probe.stdout.strip()==str(stub)
cases=[]
for name,args,locale in [('PW01',['-Syu'],None),('PW02',['-S','package with spaces','--needed'],'C'),('PW03',['--sync','--sysupgrade','--noconfirm'],None)]:
 e=dict(env)
 if locale:e['LC_ALL']=locale
 r=subprocess.run(['/usr/bin/bash',str(source),*args],capture_output=True,text=True,env=e,timeout=5)
 actual=json.loads(r.stdout)
 expected=['env','OMARCHY_UPDATE_PACMAN=1']+(['LC_ALL='+locale] if locale else [])+['systemd-run','--scope','--quiet','--collect','pacman',*args]
 item=dict(id=name,input_args=args,locale=locale,exit_code=r.returncode,actual_argv=actual,expected_argv=expected,stderr=r.stderr)
 cases.append(item);assert r.returncode==0 and actual==expected,item
record=dict(source_sha256=ORIGINAL_SHA,execution_source_sha256=NORMALIZED_SHA,root=str(root),sudo_resolved=probe.stdout.strip(),
            adaptation='Original wrapper, sudo recording executable intercepts complete launch; no sudo/env/pacman command dispatched.',cases=cases)
write(root/'results.json',(json.dumps(record,indent=2)+'\n').encode())
print(json.dumps(record))
