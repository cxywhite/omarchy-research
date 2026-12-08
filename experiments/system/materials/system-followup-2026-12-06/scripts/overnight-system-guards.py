"""Original free-space helper and non-mutating high-memory prefix with synthetic input."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'evidence/overnight-system-guards-01';OUT.mkdir(exist_ok=False)
SPACE=ROOT/'research-basecamp-omarchy-20261130/bin/omarchy-update-requires-free-space'
MEMORY=ROOT/'research-basecamp-omarchy-20261130/bin/omarchy-apply-high-memory'
def write(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
def posix(path):return '/'+path.as_posix()[0].lower()+path.as_posix()[2:]
space=OUT/'original-space.sh';write(space,SPACE.read_text(encoding='utf-8'))
memtext=MEMORY.read_text(encoding='utf-8');prefix=memtext[:memtext.index('mkdir -p "$dropin_dir"')]
assert not any(x in prefix for x in ('mktemp','chmod','rm -f','mv -f','mkdir -p'))
memory=OUT/'memory-prefix.sh';write(memory,prefix+'printf "MemoryMax=%sM\\n" "$app_max_mib"\n')
stubs=OUT/'stubs'
write(stubs/'df','#!/bin/bash\nprintf "df-called\\n" >> "$CASE_ROOT/df-calls.log"\ncat "$CASE_ROOT/df.txt"\nexit "$DF_EXIT"\n')
write(stubs/'omarchy-i18n','#!/bin/bash\nprintf "%s\\n" "$*"\n')
envbase=dict(os.environ,FIXTURE_STUBS=posix(stubs))
wrapper='export PATH="$FIXTURE_STUBS:/usr/bin:/bin"; hash -r; [[ "$(command -v df)" == "$FIXTURE_STUBS/df" ]] || exit 97; runner="$1"; shift; source "$runner" "$@"'
cases=[];threshold=10*2**30
space_cases=[('DS01-below',str(threshold-1),0,0,1),('DS02-equal',str(threshold),0,0,0),
 ('DS03-above',str(threshold+1),0,0,0),('DS04-empty','',0,0,0),('DS05-malformed','unknown',0,0,0),
 ('DS06-df-failed','',1,0,0),('DS07-force-low','1',0,1,0),('DS08-df-failed-numeric','1',1,0,1)]
for ident,value,df_exit,force,expected in space_cases:
    d=OUT/ident;d.mkdir();write(d/'df.txt','Avail\n'+value+'\n')
    env=dict(envbase,CASE_ROOT=posix(d),DF_EXIT=str(df_exit),OMARCHY_UPDATE_FORCE=str(force))
    r=subprocess.run(['D:/App/Git/bin/bash.exe','--noprofile','--norc','-c',wrapper,'fixture',posix(space)],capture_output=True,text=True,env=env,timeout=10)
    item=dict(id=ident,available_field=value,df_exit=df_exit,force=force,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,
              df_called=(d/'df-calls.log').exists(),expected_exit=expected)
    write(d/'result.json',json.dumps(item,indent=2));cases.append(item)
    assert r.returncode==expected,item
    assert item['df_called']==(not force)
memory_cases=[('HM01-below',58720255,None),('HM02-at',58720256,46080),('HM03-submib',58721279,46080),
              ('HM04-nextmib',58721280,46081),('HM05-64g',67108864,54272),('HM06-128g',134217728,119808),
              ('HM07-invalid','unknown',None),('HM08-missing',None,None)]
memrows=[]
for ident,total,expected in memory_cases:
    d=OUT/ident;d.mkdir()
    text='MemFree: 1 kB\n' if total is None else f'MemTotal: {total} kB\nMemFree: 1 kB\n'
    write(d/'meminfo',text)
    env=dict(os.environ,OMARCHY_MEMINFO=posix(d/'meminfo'),OMARCHY_USER_RUNTIME_DIR=posix(d/'unwritten-runtime'))
    r=subprocess.run(['D:/App/Git/bin/bash.exe','--noprofile','--norc',posix(memory)],capture_output=True,text=True,env=env,timeout=10)
    expected_output='' if expected is None else f'MemoryMax={expected}M\n'
    item=dict(id=ident,total_kib=total,expected_max_mib=expected,stdout=r.stdout,stderr=r.stderr,exit_code=r.returncode,
              runtime_directory_created=(d/'unwritten-runtime').exists())
    write(d/'result.json',json.dumps(item,indent=2));memrows.append(item)
    assert r.returncode==0 and r.stdout==expected_output and not item['runtime_directory_created'],item
record=dict(sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (SPACE,MEMORY)},
            adaptation='Free-space original sourced with verified df recording stub; high-memory prefix stops before mkdir and emits arithmetic only.',
            space_cases=cases,memory_cases=memrows)
write(OUT/'results.json',json.dumps(record,indent=2));assert json.loads((OUT/'results.json').read_text())==record
print(json.dumps(record,indent=2))
