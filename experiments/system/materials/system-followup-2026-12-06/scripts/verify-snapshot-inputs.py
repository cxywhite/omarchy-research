"""Recheck chronological inputs and execute only the non-destructive migration prefix."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'evidence/snapshot-input-review-01'
OUT.mkdir(exist_ok=False)
prior=json.loads((TASK/'evidence/snapper-original-01/results.json').read_text(encoding='utf-8'))
selector=TASK/'evidence/snapper-original-01/original-selector.exe'
rows=[]
for case in prior['cases']:
    lines=case['input'].strip().splitlines()
    if case['id'] in [f'SN{i:02}' for i in range(1,9)]:
        revised=[lines[0]]
        now=int(lines[0].split()[4])
        for line in lines[1:]:
            fields=line.split();number=int(fields[0])
            fields[1]=str(now-7201-(15-number)*60 if number<=15 else now-90+(number-16)*15)
            revised.append(' '.join(fields))
        lines=revised
    timestamps=[int(line.split()[1]) for line in lines[1:]]
    assert timestamps==sorted(timestamps),case['id']
    payload='\n'.join(lines)+'\n'
    result=subprocess.run([str(selector)],input=payload,capture_output=True,text=True)
    actual=json.loads(result.stdout)
    rows.append(dict(id=case['id'],input=payload,actual=actual,expected=case['expected'],exit_code=result.returncode))
    assert result.returncode==0 and actual==case['expected']

migration=ROOT/'research-basecamp-omarchy-20261130/migrations/1784809452.sh'
text=migration.read_text(encoding='utf-8')
prefix=text[:text.index('echo "Deleting')]
assert 'snapper -c root delete' not in prefix
script=OUT/'selection-prefix.sh'
script.write_text(prefix+'\nprintf "%s\\n" "$leaked"\n',encoding='utf-8',newline='\n')
stubs=OUT/'stubs';stubs.mkdir()
(stubs/'snapper').write_text('#!/bin/bash\nif [[ "$*" != "-c root --csvout list --columns number,cleanup" ]]; then exit 96; fi\ncat "$FIXTURE_CSV"\n',encoding='utf-8',newline='\n')
(stubs/'sudo').write_text('#!/bin/bash\ncase "$1" in snapper|grep) command="$1"; shift; exec "$command" "$@";; *) exit 97;; esac\n',encoding='utf-8',newline='\n')
def bashpath(path):
    path=path.resolve().as_posix()
    return '/'+path[0].lower()+path[2:]
timeline=[]
for name,config,csv,expected in [
    ('TL01-original-yes','TIMELINE_CREATE="yes"\n','number,cleanup\n1,number\n22,timeline\n23,timeline\n',[]),
    ('TL02-template-no','TIMELINE_CREATE="no"\n','number,cleanup\n1,number\n22,timeline\n23,timeline\n',[22,23]),
    ('TL03-no-timeline','TIMELINE_CREATE="no"\n','number,cleanup\n1,number\n',[]),
    ('TL04-missing-config',None,'number,cleanup\n22,timeline\n',[])]:
    directory=OUT/name;directory.mkdir()
    config_path=directory/'root.conf';csv_path=directory/'snapshots.csv'
    if config is not None:config_path.write_text(config,encoding='utf-8',newline='\n')
    csv_path.write_text(csv,encoding='utf-8',newline='\n')
    env=dict(os.environ,PATH=str(stubs)+';D:/App/Git/usr/bin;D:/App/Git/bin;'+os.environ['PATH'],
             OMARCHY_SNAPPER_CONFIG_PATH=bashpath(config_path),FIXTURE_CSV=bashpath(csv_path))
    result=subprocess.run(['D:/App/Git/bin/bash.exe',bashpath(script)],capture_output=True,text=True,env=env)
    ids=[int(line) for line in result.stdout.splitlines() if line.isdigit()]
    timeline.append(dict(id=name,config=config,input_csv=csv,stdout=result.stdout,stderr=result.stderr,
                         exit_code=result.returncode,selected=ids,expected=expected))
    assert result.returncode==0 and ids==expected,timeline[-1]
record=dict(chronology='Corrected synthetic timestamps to increase with snapshot IDs; selection output unchanged.',
            selector_sha256=hashlib.sha256(selector.read_bytes()).hexdigest(),number_cases=rows,timeline_cases=timeline,
            migration_sha256=hashlib.sha256(migration.read_bytes()).hexdigest(),
            adaptation='Only original migration prefix before deletion loop; snapper supplies synthetic CSV; sudo accepts grep or recording snapper only.',
            supersedes='The earlier Python unreadable=None case was not an execution of root fallback and is excluded from findings.')
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert json.loads((OUT/'results.json').read_text(encoding='utf-8'))==record
print(json.dumps(dict(number_cases=len(rows),timeline_cases=timeline),indent=2))
