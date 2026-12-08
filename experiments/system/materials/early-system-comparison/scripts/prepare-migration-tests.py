"""Prepare source-pinned migration/recovery fixture tests without touching real state."""
from pathlib import Path
import base64, hashlib, json, subprocess

ROOT=Path(__file__).resolve().parents[1]
workspace=ROOT.parents[2]
repo=workspace/'research-basecamp-omarchy-20261130'
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
assert commit=='58a8c6aec092c4dd92fce019d941d0dc63794209'
assert not subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--','bin/omarchy-migrate'],text=True).strip()
raw=(repo/'bin/omarchy-migrate').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='984d83a28bbddbdaec56b3fd4677fe228d3948a1e782bee86abdf9a8f82f1857'
out=ROOT/'sources/omarchy/bin/omarchy-migrate'
with out.open('xb') as f:f.write(raw)
assert out.read_bytes()==raw

body=r'''
from pathlib import Path
import base64, hashlib, json, os, subprocess, time
BASE=Path(__file__).resolve().parent
FIX=BASE/'migration-recovery-fixtures-v1'
FIX.mkdir(exist_ok=False)
if Path('/var/lib/pacman/db.lck').exists():raise RuntimeError('Package transaction active; fixture not run')
def write_new(p,b):
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
def run(args,**kwargs):
    p=subprocess.run(args,capture_output=True,text=True,timeout=12,**kwargs)
    return {'rc':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}
def checked(args):
    x=run(args)
    if x['rc']:raise RuntimeError(x)
    return x
RESULTS=[]
def emit(name,**kwargs):
    r={'test':name,**kwargs};RESULTS.append(r);print(json.dumps(r),flush=True)

script=FIX/'original-migration-script.sh'
write_new(script,base64.b64decode(SOURCE_B64))
stubs=FIX/'stubs';stubs.mkdir()
for name,content in [('omarchy-i18n',b'#!/bin/bash\nprintf "%s\\n" "$1"\n'),('omarchy-notification-dismiss',b'#!/bin/bash\nexit 0\n')]:
    p=stubs/name;write_new(p,content);p.chmod(0o700)
live=FIX/'live';saved=FIX/'before-migration';state=FIX/'shared-personal-state'
checked(['btrfs','subvolume','create',str(live)])
(live/'migrations').mkdir()
migration=b'#!/bin/bash\nset -euo pipefail\nset -o noclobber\nprintf "system-setting-installed\\n" > "$OMARCHY_PATH/system-setting.txt"\n'
write_new(live/'migrations'/'01-setting.sh',migration)
checked(['btrfs','subvolume','snapshot','-r',str(live),str(saved)])
def invoke(root,markers,pending=False):
    env=dict(os.environ,OMARCHY_PATH=str(root),OMARCHY_MIGRATION_STATE=str(markers),PATH=str(stubs)+':'+os.environ['PATH'])
    return run(['/bin/bash','--noprofile','--norc',str(script)]+(['--pending'] if pending else []),env=env)
initial=invoke(live,state)
emit('migration-before-recovery',actual=initial,setting_present=(live/'system-setting.txt').exists(),marker_present=(state/'01-setting.sh').exists(),
     passed=initial['rc']==0 and (live/'system-setting.txt').exists() and (state/'01-setting.sh').exists() and not (saved/'system-setting.txt').exists())

for case,markers in [('retained-personal-state',state),('independent-fresh-state',FIX/'fresh-personal-state')]:
    target=FIX/case
    checked(['btrfs','subvolume','snapshot',str(saved),str(target)])
    pending=invoke(target,markers,True)
    result=invoke(target,markers)
    exists=(target/'system-setting.txt').exists()
    expected=case=='independent-fresh-state'
    emit('migration-after-real-snapshot-copy',case=case,pending=pending,actual=result,
         setting_present=exists,marker_present=(markers/'01-setting.sh').exists(),
         passed=result['rc']==0 and exists==expected and pending['rc']==(0 if expected else 1))

for status in [75,42]:
    root=FIX/('migration-status-'+str(status));(root/'migrations').mkdir(parents=True)
    markers=FIX/('status-markers-'+str(status))
    write_new(root/'migrations'/'01-dependent.sh',('exit '+str(status)+'\n').encode())
    write_new(root/'migrations'/'02-following.sh',migration)
    result=invoke(root,markers)
    after=invoke(root,markers,True)
    marker_count=len(list(markers.iterdir())) if markers.exists() else 0
    emit('migration-failure-queue',migration_rc=status,actual=result,pending_after=after,
         completed_markers=marker_count,later_migration_ran=(root/'system-setting.txt').exists(),
         passed=result['rc']==(0 if status==75 else 42) and marker_count==0 and not (root/'system-setting.txt').exists() and after['rc']==0)

emit('original-fixtures-preserved',live_setting_present=(live/'system-setting.txt').exists(),
     saved_setting_absent=not (saved/'system-setting.txt').exists(),shared_marker_present=(state/'01-setting.sh').exists(),
     original_script_sha256=hashlib.sha256(script.read_bytes()).hexdigest())
with (FIX/'results.json').open('x') as f:json.dump(RESULTS,f,indent=2)
checks=[r for r in RESULTS if 'passed' in r]
print(json.dumps({'migration_tests':len(checks),'passed':sum(x['passed'] for x in checks),'all_passed':all(x['passed'] for x in checks)}),flush=True)
print('MIGRATION_SUITE_COMPLETE',flush=True)
'''
code='SOURCE_B64='+repr(base64.b64encode(raw).decode())+'\n'+body
compile(code,'guest-migration-recovery-v1.py','exec')
out=ROOT/'scripts/guest-migration-recovery-v1.py'
with out.open('x',encoding='utf-8',newline='\n') as f:f.write(code)
assert out.read_text(encoding='utf-8')==code
record={'commit':commit,'source':'omarchy/bin/omarchy-migrate','sha256':hashlib.sha256(raw).hexdigest(),
        'public_url':'https://github.com/omacom/omarchy/blob/'+commit+'/bin/omarchy-migrate','guest_script':out.name}
p=ROOT/'validation/migration-source-selection-v1.json'
with p.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads(p.read_text())==record
print(json.dumps(record))
