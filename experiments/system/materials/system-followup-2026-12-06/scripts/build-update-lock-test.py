"""Embed the inspected fixed Omarchy lock script into a new isolated guest test."""
import base64
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
source=ROOT/'research-basecamp-omarchy-20261130/bin/omarchy-update-lock'
raw=source.read_bytes();normalized=raw.decode('utf-8').replace('\r\n','\n').encode()
assert 'exec {OMARCHY_UPDATE_LOCK_FD}<>' in normalized.decode()
driver=r'''
import base64,hashlib,json,os,select,stat,subprocess,sys,time
from pathlib import Path
root=Path('/var/tmp/omarchy-night-lock-20261207-01')
assert not root.exists()
root.mkdir(mode=0o700)
def write(path,data):
 with path.open('xb') as f:f.write(data)
source=root/'original-lock.sh';write(source,base64.b64decode(SOURCE_B64))
assert hashlib.sha256(source.read_bytes()).hexdigest()==NORMALIZED_SHA
startup=root/'bash-env.sh';write(startup,b'omarchy-i18n() { printf "%s\\n" "$*"; }\n')
runtime=root/'runtime';runtime.mkdir(mode=0o700)
assert stat.S_IMODE(runtime.stat().st_mode)==0o700
env=dict(os.environ,XDG_RUNTIME_DIR=str(runtime),BASH_ENV=str(startup));env.pop('OMARCHY_UPDATE_LOCK_FD',None)
cases=[]
def run(name,args,extra=None):
 e=dict(env);e.update(extra or {})
 r=subprocess.run(['/usr/bin/bash',str(source),*args],capture_output=True,text=True,env=e,timeout=5)
 item=dict(case=name,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr);cases.append(item);return item
assert run('LK01-held-without-fd',['held'])['exit_code']==1
holder_code=r"""
import json,os,select,subprocess,sys
fd=int(os.environ['OMARCHY_UPDATE_LOCK_FD'])
a=subprocess.run(['/usr/bin/bash',sys.argv[1],'held'],pass_fds=(fd,),capture_output=True,text=True)
b=subprocess.run(['/usr/bin/bash',sys.argv[1],'held'],capture_output=True,text=True)
print(json.dumps(dict(pid=os.getpid(),fd=fd,inherited_held_exit=a.returncode,closed_fd_held_exit=b.returncode)),flush=True)
ready,_,_=select.select([sys.stdin],[],[],8)
if ready:sys.stdin.readline()
print('holder-complete',flush=True)
"""
holder=subprocess.Popen(['/usr/bin/bash',str(source),'run',sys.executable,'-B','-c',holder_code,str(source)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
identity=json.loads(holder.stdout.readline());assert identity['inherited_held_exit']==0 and identity['closed_fd_held_exit']==1
lock=runtime/'omarchy-update.lock';first=lock.read_bytes();write(root/'holder-diagnostic-before-contender.txt',first)
contender=run('LK02-concurrent-rejected',['run',sys.executable,'-c','print("CONTENDER_EXECUTED")'])
after=lock.read_bytes()
assert contender['exit_code']==1 and 'CONTENDER_EXECUTED' not in contender['stdout'] and after==first
assert str(identity['pid']) in contender['stdout']
holder.stdin.write('release\n');holder.stdin.flush();out,err=holder.communicate(timeout=10)
assert holder.returncode==0 and 'holder-complete' in out
cases.append(dict(case='LK03-inherited-descriptor',identity=identity,holder_exit=holder.returncode,stdout=out,stderr=err,
                  diagnostic_before=first.decode(),diagnostic_after_contender=after.decode()))
write(root/'released-diagnostic-before-reacquire.txt',lock.read_bytes())
reacquired=run('LK04-reacquire-existing-file',['run',sys.executable,'-c','print("REACQUIRED")'])
assert reacquired['exit_code']==0 and reacquired['stdout'].strip()=='REACQUIRED'
unsafe=root/'unsafe-runtime';unsafe.mkdir(mode=0o755)
assert stat.S_IMODE(unsafe.stat().st_mode)!=0o700
refused=run('LK05-unsafe-directory',['run','true'],dict(XDG_RUNTIME_DIR=str(unsafe)))
assert refused['exit_code']==1 and not (unsafe/'omarchy-update.lock').exists()
nonregular=root/'nonregular-runtime';nonregular.mkdir(mode=0o700)
(nonregular/'omarchy-update.lock').mkdir(mode=0o700)
refused=run('LK06-nonregular-lock',['run','true'],dict(XDG_RUNTIME_DIR=str(nonregular)))
assert refused['exit_code']==1
assert run('LK07-missing-command',['run'])['exit_code']==2
files={str(p.relative_to(root)):dict(size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in root.rglob('*') if p.is_file()}
result=dict(root=str(root),source_sha256=ORIGINAL_SHA,execution_source_sha256=NORMALIZED_SHA,cases=cases,files=files)
write(root/'results.json',(json.dumps(result,indent=2)+'\n').encode())
print(json.dumps(result))
'''
script='SOURCE_B64='+repr(base64.b64encode(normalized).decode())+'\nORIGINAL_SHA='+repr(hashlib.sha256(raw).hexdigest())+'\nNORMALIZED_SHA='+repr(hashlib.sha256(normalized).hexdigest())+'\n'+driver
out=TASK/'scripts/overnight-update-lock.py'
with out.open('x',encoding='utf-8') as f:f.write(script)
with (TASK/'analysis/overnight-update-lock-build.json').open('x',encoding='utf-8') as f:
    json.dump(dict(source=str(source.relative_to(ROOT)),source_sha256=hashlib.sha256(raw).hexdigest(),normalized_sha256=hashlib.sha256(normalized).hexdigest(),script_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                   adaptation='CRLF->LF execution copy; dedicated new XDG runtime dirs, translation stub only; flock/readlink/stat are real.'),f,indent=2)
print(str(out))
