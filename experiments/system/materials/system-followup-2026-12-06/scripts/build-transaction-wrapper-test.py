"""Embed original wrapper; intercept sudo at an explicit verified fixture path."""
import base64
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'research-basecamp-omarchy-20261130/bin/omarchy-update-pacman';raw=SOURCE.read_bytes()
normalized=raw.decode('utf-8').replace('\r\n','\n').encode()
driver=r'''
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
'''
out=TASK/'scripts/overnight-transaction-wrapper.py'
script='SOURCE_B64='+repr(base64.b64encode(normalized).decode())+'\nORIGINAL_SHA='+repr(hashlib.sha256(raw).hexdigest())+'\nNORMALIZED_SHA='+repr(hashlib.sha256(normalized).hexdigest())+'\n'+driver
with out.open('x',encoding='utf-8') as f:f.write(script)
with (TASK/'analysis/overnight-transaction-wrapper-build.json').open('x',encoding='utf-8') as f:
    json.dump(dict(source=str(SOURCE.relative_to(ROOT)),source_sha256=hashlib.sha256(raw).hexdigest(),output_sha256=hashlib.sha256(out.read_bytes()).hexdigest()),f,indent=2)
print(str(out))
