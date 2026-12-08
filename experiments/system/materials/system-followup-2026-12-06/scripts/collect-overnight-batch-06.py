"""Archive original update-lock execution and synthetic guard boundaries."""
import base64
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-06';OUT.mkdir(exist_ok=False)
manifest={};records={}
for label in ('overnight-batch06-preflight','overnight-update-lock-01','overnight-update-lock-export-01'):
    p=LAB/f'{label}.json';raw=p.read_bytes()
    with (OUT/p.name).open('xb') as f:f.write(raw)
    assert (OUT/p.name).read_bytes()==raw
    records[label]=json.loads(raw);assert records[label]['exit_code']==0
    manifest[label]=dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
export=json.loads(records['overnight-update-lock-export-01']['stdout'])
dest=OUT/'guest-files';dest.mkdir()
for item in export['files']:
    relative=Path(item['path']);assert not relative.is_absolute() and '..' not in relative.parts
    target=dest/relative;assert target.resolve().is_relative_to(dest.resolve())
    target.parent.mkdir(parents=True,exist_ok=True)
    data=base64.b64decode(item['base64']);assert hashlib.sha256(data).hexdigest()==item['sha256']
    with target.open('xb') as f:f.write(data)
    assert target.read_bytes()==data
lock=json.loads(records['overnight-update-lock-01']['stdout'])
assert len(lock['cases'])==7
assert json.loads((dest/'results.json').read_text())==lock
original=ROOT/'research-basecamp-omarchy-20261130/bin/omarchy-update-lock'
assert hashlib.sha256(original.read_bytes()).hexdigest()==lock['source_sha256']
assert hashlib.sha256((dest/'original-lock.sh').read_bytes()).hexdigest()==lock['execution_source_sha256']
guards_path=TASK/'evidence/overnight-system-guards-01/results.json';guards=json.loads(guards_path.read_text())
assert len(guards['space_cases'])==len(guards['memory_cases'])==8
for name,digest in guards['sources'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
result=dict(guest_sources=manifest,lock_cases=lock['cases'],exported_files=[dict(path=x['path'],sha256=x['sha256']) for x in export['files']],
            space_cases=guards['space_cases'],high_memory_cases=guards['memory_cases'],
            guards_source=dict(path=str(guards_path.relative_to(TASK)),sha256=hashlib.sha256(guards_path.read_bytes()).hexdigest()))
with (TASK/'analysis/overnight-batch-06.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads((TASK/'analysis/overnight-batch-06.json').read_text())==result
print(json.dumps(dict(lock_cases=len(lock['cases']),exported_files=len(export['files']),disk_cases=8,memory_cases=8,hashes_verified=True),indent=2))
