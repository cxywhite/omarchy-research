"""Run original pacman upgrade guard over synthetic command-line fields only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'research-basecamp-omarchy-20261130/bin/omarchy-update-pacman-guard'
HOOK=ROOT/'research-basecamp-omarchy-20261130/default/libalpm/hooks/00-omarchy-update-guard.hook'
OUT=TASK/'evidence/overnight-pacman-guard-01';OUT.mkdir(exist_ok=False)
text=SOURCE.read_text(encoding='utf-8');hook=HOOK.read_text(encoding='utf-8')
assert 'When = PreTransaction' in hook and 'AbortOnFail' in hook and 'Operation = Upgrade' in hook
copy=OUT/'original-guard.sh'
with copy.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
cases=[('PG01','pacman -Syu',0,0,1),('PG02','pacman -S -y -u',0,0,1),
       ('PG03','pacman --sync --sysupgrade',0,0,1),('PG04','pacman -Suu',0,0,1),
       ('PG05','pacman -S package',0,0,0),('PG06','pacman -Sy',0,0,0),
       ('PG07','pacman -U package.pkg.tar.zst',0,0,0),('PG08','pacman -Qu',0,0,0),
       ('PG09','pacman -Syu --downloadonly',0,0,1),('PG10','pacman --sysupgrade',0,0,0),
       ('PG11','pacman -Syu',1,0,0),('PG12','pacman -Syu',0,1,0),
       ('PG13','pacman -Syu',2,2,1),('PG14','pacman --sync -u --noconfirm',0,0,1)]
results=[]
for ident,command,internal,override,expected in cases:
    env=dict(os.environ,OMARCHY_PACMAN_CMDLINE=command,OMARCHY_UPDATE_PACMAN=str(internal),OMARCHY_ALLOW_DIRECT_PACMAN=str(override))
    r=subprocess.run(['D:/App/Git/bin/bash.exe','--noprofile','--norc',str(copy)],capture_output=True,text=True,env=env,timeout=5)
    result=dict(id=ident,command=command,internal=internal,override=override,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,expected_exit=expected)
    with (OUT/f'{ident}.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    assert r.returncode==expected,result
    assert ('omarchy update' in r.stderr)==bool(expected)
    results.append(result)
record=dict(sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (SOURCE,HOOK)},
            adaptation='Original guard with supported synthetic OMARCHY_PACMAN_CMDLINE; no pacman invoked, no real transaction hook execution.',cases=results)
with (OUT/'results.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads((OUT/'results.json').read_text())==record
print(json.dumps([dict(id=r['id'],command=r['command'],exit=r['exit_code']) for r in results],indent=2))
