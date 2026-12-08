"""Inject marker-write failure after a successful synthetic migration."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'evidence/overnight-marker-handoff-02';OUT.mkdir(exist_ok=False)
SOURCE=ROOT/'deliverables/2026-12-04/system-comparison/sources/omarchy/bin/omarchy-migrate'
BASH='D:/App/Git/bin/bash.exe'
def write(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
def posix(path):return '/'+path.as_posix()[0].lower()+path.as_posix()[2:]
copy=OUT/'original-omarchy-migrate';write(copy,SOURCE.read_text(encoding='utf-8'))
stubs=OUT/'stubs'
write(stubs/'omarchy-i18n','#!/bin/bash\nprintf "%s\\n" "$*"\n')
write(stubs/'omarchy-notification-dismiss','#!/bin/bash\nprintf "dismiss\\n" >> "$CASE_ROOT/notification.log"\n')
write(stubs/'touch','#!/bin/bash\nif [[ "$1" == "$OMARCHY_MIGRATION_STATE/020-b.sh" && "$FAIL_MARKER" == "1" && ! -f "$CASE_ROOT/allow-marker" ]]; then printf "marker-failure\\n" >> "$CASE_ROOT/fault.log"; exit 73; fi\nexec /usr/bin/touch "$@"\n')
assert subprocess.run([BASH,'-c','test ! -e /var/lib/pacman/db.lck'],capture_output=True,timeout=5).returncode==0
records=[]
for ident,mode in [('MH01','marker-fail-append'),('MH02','marker-fail-idempotent'),('MH03','zero-without-config'),('MH04','empty-marker'),('MH05','marker-text')]:
    d=OUT/ident;d.mkdir();state=d/'state';migrations=d/'omarchy/migrations'
    for name in ('010-a','020-b','030-c'):
        letter=name[-1].upper();body=f'#!/bin/bash\nprintf "{letter}\\n" >> "$CASE_ROOT/trace.log"\n'
        if letter=='B' and mode=='zero-without-config':body+='exit 0\n'
        elif letter=='B' and mode=='marker-fail-append':body+='printf "B-config\\n" >> "$CASE_ROOT/config-B"\n'
        else:body+=f'if [[ ! -f "$CASE_ROOT/config-{letter}" ]]; then printf "{letter}-config\\n" > "$CASE_ROOT/config-{letter}"; fi\n'
        write(migrations/(name+'.sh'),body)
    if mode=='empty-marker':write(state/'020-b.sh','')
    if mode=='marker-text':write(state/'020-b.sh','older-migration-content-hash-not-validated\n')
    env=dict(os.environ,OMARCHY_PATH=posix(d/'omarchy'),OMARCHY_MIGRATION_STATE=posix(state),CASE_ROOT=posix(d),
             FAIL_MARKER='1' if mode.startswith('marker-fail') else '0',FIXTURE_STUBS=posix(stubs),
             PATH=str(stubs)+';D:/App/Git/usr/bin;D:/App/Git/bin;'+os.environ['PATH'])
    def run(args=()):
        wrapper='export PATH="$FIXTURE_STUBS:/usr/bin:/bin"; hash -r; [[ "$(command -v touch)" == "$FIXTURE_STUBS/touch" ]] || exit 97; runner="$1"; shift; source "$runner" "$@"'
        r=subprocess.run([BASH,'--noprofile','--norc','-c',wrapper,'fixture',posix(copy),*args],capture_output=True,text=True,env=env,timeout=15)
        return dict(args=list(args),exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,
                    markers={p.name:p.read_text() for p in state.iterdir()} if state.exists() else {},
                    configs={p.name:p.read_text() for p in d.glob('config-*')},
                    trace=(d/'trace.log').read_text().splitlines() if (d/'trace.log').exists() else [])
    first=run();pending=run(['--pending'])
    write(d/'first.json',json.dumps(first,indent=2));write(d/'pending.json',json.dumps(pending,indent=2))
    # Read-only state checks happen before the next write after the injected failure.
    if mode.startswith('marker-fail'):
        assert first['exit_code']==73 and first['trace']==['A','B']
        assert '020-b.sh' not in first['markers'] and pending['stdout'].splitlines()==['020-b.sh','030-c.sh']
        write(d/'allow-marker','ready\n')
    else:assert first['exit_code']==0
    second=run();assert second['exit_code']==0 and len(second['markers'])==3
    if mode=='marker-fail-append':assert second['configs']['config-B']=='B-config\nB-config\n'
    if mode=='marker-fail-idempotent':assert second['configs']['config-B']=='B-config\n'
    if mode in ('empty-marker','marker-text'):assert second['trace']==['A','C'] and 'config-B' not in second['configs']
    if mode=='zero-without-config':assert second['trace']==['A','B','C'] and 'config-B' not in second['configs']
    item=dict(id=ident,mode=mode,first=first,pending=pending,second=second)
    write(d/'results.json',json.dumps(item,indent=2));records.append(item)
result=dict(source=str(SOURCE.relative_to(ROOT)),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            adaptation='Original runner sourced in a dedicated Bash after explicit PATH and command-resolution check; touch fails only synthetic B marker until fixture allow file appears. No real permission/storage fault.',cases=records)
write(OUT/'results.json',json.dumps(result,indent=2))
assert json.loads((OUT/'results.json').read_text())==result
print(json.dumps([dict(id=r['id'],exits=[r['first']['exit_code'],r['second']['exit_code']],trace=r['second']['trace'],config_b=r['second']['configs'].get('config-B')) for r in records],indent=2))
