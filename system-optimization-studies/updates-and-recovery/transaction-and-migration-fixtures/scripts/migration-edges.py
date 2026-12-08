"""Original Omarchy runner: repeated defer/failure, late insertion, FD isolation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'evidence/overnight-migration-edges-01'
OUT.mkdir(exist_ok=False)
SOURCE=ROOT/'deliverables/2026-12-04/system-comparison/sources/omarchy/bin/omarchy-migrate'
BASH='D:/App/Git/bin/bash.exe'
def write(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
def posix(path):return '/'+path.as_posix()[0].lower()+path.as_posix()[2:]
copy=OUT/'original-omarchy-migrate'
write(copy,SOURCE.read_text(encoding='utf-8'))
stubs=OUT/'stubs'
write(stubs/'omarchy-i18n','#!/bin/bash\nprintf "%s\\n" "$*"\n')
write(stubs/'omarchy-notification-dismiss','#!/bin/bash\nprintf "dismiss\\n" >> "$CASE_ROOT/notification.log"\nexit "$NOTIFICATION_STATUS"\n')
probe=subprocess.run([BASH,'-c','test ! -e /var/lib/pacman/db.lck'],capture_output=True,timeout=5)
assert probe.returncode==0
records=[]
for ident,mode in [('MX01','fail-twice'),('MX02','defer-twice'),('MX03','late-insert'),('MX04','fd-isolation'),('MX05','notification-fails')]:
    d=OUT/ident;d.mkdir();migrations=d/'omarchy/migrations';state=d/'state'
    env=dict(os.environ,OMARCHY_PATH=posix(d/'omarchy'),OMARCHY_MIGRATION_STATE=posix(state),CASE_ROOT=posix(d),
             PATH=str(stubs)+';D:/App/Git/usr/bin;D:/App/Git/bin;'+os.environ['PATH'],
             NOTIFICATION_STATUS='54' if mode=='notification-fails' else '0')
    for name in ('010-a','020-b','030-c'):
        letter=name[-1].upper()
        body=f'#!/bin/bash\nprintf "{letter}\\n" >> "$CASE_ROOT/trace.log"\n'
        if letter=='B' and mode in ('fail-twice','defer-twice'):
            code=42 if mode=='fail-twice' else 75
            body+=f'[[ -f "$CASE_ROOT/ready" ]] || exit {code}\n'
        if letter=='B' and mode=='fd-isolation':
            body+='if ( : <&3 ) 2>/dev/null; then printf "open\\n" >> "$CASE_ROOT/fd3.log"; exit 92; else printf "closed\\n" >> "$CASE_ROOT/fd3.log"; fi\n'
        body+=f'if [[ ! -f "$CASE_ROOT/config-{letter}" ]]; then printf "{letter}\\n" > "$CASE_ROOT/config-{letter}"; fi\n'
        write(migrations/(name+'.sh'),body)
    write(migrations/'015-ignored.txt','This file must never execute.\n')
    def call(args=()):
        r=subprocess.run([BASH,'--noprofile','--norc',posix(copy),*args],capture_output=True,text=True,env=env,timeout=15)
        return dict(args=list(args),exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,
                    state_exists=state.exists(),markers=sorted(p.name for p in state.iterdir()) if state.exists() else [],
                    trace=(d/'trace.log').read_text().splitlines() if (d/'trace.log').exists() else [])
    pending=call(['--pending'])
    assert pending['exit_code']==0 and not pending['state_exists'] and not pending['trace']
    rounds=[call(),call()]
    if mode in ('fail-twice','defer-twice'):
        assert rounds[1]['trace']==['A','B','B'] and rounds[1]['markers']==['010-a.sh']
        assert rounds[0]['exit_code']==rounds[1]['exit_code']==(42 if mode=='fail-twice' else 0)
        write(d/'ready','ready\n');rounds.append(call())
        assert rounds[-1]['trace']==['A','B','B','B','C']
    elif mode=='late-insert':
        write(migrations/'015-late.sh','#!/bin/bash\nprintf "LATE\\n" >> "$CASE_ROOT/trace.log"\n')
        rounds.append(call());assert rounds[-1]['trace']==['A','B','C','LATE']
    else:assert rounds[-1]['trace']==['A','B','C']
    assert rounds[-1]['exit_code']==0
    no_pending=call(['--pending']);assert no_pending['exit_code']==1 and no_pending['stdout']==''
    record=dict(id=ident,mode=mode,pending_before=pending,rounds=rounds,pending_after=no_pending,
                fd3=(d/'fd3.log').read_text().strip() if (d/'fd3.log').exists() else None)
    write(d/'results.json',json.dumps(record,indent=2));records.append(record)
assert records[3]['fd3']=='closed'
result=dict(source=str(SOURCE.relative_to(ROOT)),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            execution_copy_sha256=hashlib.sha256(copy.read_bytes()).hexdigest(),cases=records)
write(OUT/'results.json',json.dumps(result,indent=2))
assert json.loads((OUT/'results.json').read_text())==result
print(json.dumps([dict(id=r['id'],mode=r['mode'],trace=r['rounds'][-1]['trace'],exits=[x['exit_code'] for x in r['rounds']],fd3=r['fd3']) for r in records],indent=2))
