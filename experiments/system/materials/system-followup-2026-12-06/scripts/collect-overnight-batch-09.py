"""Preserve real root fallback reads and verify each exported synthetic config."""
import base64
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-09';OUT.mkdir(exist_ok=False)
records={};sources={}
for label in ('overnight-batch09-preflight','overnight-snapshot-access-01','overnight-snapshot-access-export-01'):
    p=LAB/f'{label}.json';raw=p.read_bytes()
    with (OUT/p.name).open('xb') as f:f.write(raw)
    assert (OUT/p.name).read_bytes()==raw
    records[label]=json.loads(raw);assert records[label]['exit_code']==0
    sources[label]=dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
export=json.loads(records['overnight-snapshot-access-export-01']['stdout']);dest=OUT/'guest-files';dest.mkdir()
assert len(export['files'])==19
for r in export['files']:
    relative=Path(r['path']);assert not relative.is_absolute() and '..' not in relative.parts
    target=dest/relative;assert target.resolve().is_relative_to(dest.resolve())
    target.parent.mkdir(parents=True,exist_ok=True);data=base64.b64decode(r['base64'])
    assert hashlib.sha256(data).hexdigest()==r['sha256']
    with target.open('xb') as f:f.write(data)
result=json.loads(records['overnight-snapshot-access-01']['stdout'])
assert result==json.loads((dest/'results.json').read_text())
source=ROOT/'research-basecamp-omarchy-20261130/migrations/1784809452.sh'
assert hashlib.sha256(source.read_bytes()).hexdigest()==result['source_sha256']
for r in result['cases']:
    assert r['exit_code']==0 and r['selected']==r['expected']
    assert (dest/r['id']/'root.conf').read_text()==r['content']
    assert r['readable_by_lab']==(not r['root_only'])
    if r['root_only']:
        assert r['creation']['uid']==0 and r['creation']['mode']==0o600
        assert hashlib.sha256((dest/r['id']/'root.conf').read_bytes()).hexdigest()==r['creation']['sha256']
record=dict(guest_sources=sources,source_sha256=result['source_sha256'],cases=result['cases'],exported_files=[dict(path=r['path'],sha256=r['sha256']) for r in export['files']])
with (TASK/'analysis/overnight-batch-09.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads((TASK/'analysis/overnight-batch-09.json').read_text())==record
print(json.dumps(dict(cases=5,exported_files=19,root_only_fixtures=4,hashes_verified=True),indent=2))
