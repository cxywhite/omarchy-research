"""Read-only evidence verification plus a new bounded manifest, no reruns or cleanup."""
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'validation/release-ready-01.json';assert not OUT.exists()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
export_path=ROOT/'experiments/cross-system-lab-2026-12-04/evidence/overnight-wrapper-evidence-export-01.json'
export_record=load(export_path);assert export_record['exit_code']==0
payload=json.loads(export_record['stdout']);assert len(payload['files'])==3
dest=TASK/'evidence/wrapper-archive-01';dest.mkdir(exist_ok=False)
for item in payload['files']:
    assert item['path'] in ('original-wrapper.sh','sudo','results.json')
    data=base64.b64decode(item['base64']);assert hashlib.sha256(data).hexdigest()==item['sha256']
    with (dest/item['path']).open('xb') as f:f.write(data)
    assert digest(dest/item['path'])==item['sha256']
with (dest/'export-record.json').open('xb') as f:f.write(export_path.read_bytes())
assert load(dest/'results.json')==json.loads(load(TASK/'evidence/overnight-batch-08/overnight-transaction-wrapper-01.json')['stdout'])

audit=load(TASK/'validation/overnight-cross-audit-02.json')
checked=[]
for name,value in audit['checked_hashes'].items():
    path=ROOT/name;assert digest(path)==value,name;checked.append(name)
recovery=load(TASK/'evidence/overnight-recovery-state-02/results.json')
assert recovery['exit_code']==0 and len(recovery['cases'])==14
for name,value in recovery['sources'].items():assert digest(ROOT/name)==value;checked.append(name)
primary=[]
for name,value in audit['primary_reports_at_audit'].items():
    assert digest(ROOT/name)==value['sha256'];primary.append(name)

links=[];broken=[];docs=[]
for directory in (ROOT/'deliverables/2026-12-07/system-overnight-results',ROOT/'deliverables/2026-12-06/system-experiment-results'):
    for path in directory.glob('*.md'):
        text=path.read_text(encoding='utf-8');docs.append(path)
        assert '灵矶' not in text
        for link in re.findall(r'\]\(([^)]+)\)',text):
            if '://' in link or link.startswith('#'):continue
            target=(path.parent/link.split('#')[0]).resolve();links.append(dict(file=str(path.relative_to(ROOT)),link=link))
            if not target.exists():broken.append(links[-1])
assert not broken,broken
scripts=list((TASK/'scripts').glob('*.py'))
for path in scripts:ast.parse(path.read_text(encoding='utf-8'),filename=str(path))

# Inventory meaningful material only. Compiler caches and VM disk backups stay where they are.
inventory=[]
for category in ('scripts','analysis','evidence','validation'):
    for folder,dirs,files in os.walk(TASK/category):
        dirs[:]=[d for d in dirs if d not in ('zig-global-cache','zig-local-cache','__pycache__')]
        for name in sorted(files):
            path=Path(folder)/name
            assert not path.is_symlink(),path
            inventory.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=digest(path)))
for path in docs:inventory.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=digest(path)))
inventory_path=TASK/'validation/retained-evidence-manifest-01.json'
with inventory_path.open('x',encoding='utf-8') as f:json.dump(dict(scope='Task scripts,analysis,evidence,validation excluding compiler caches; both supplement document directories. VM disk backups and portable toolchain excluded, retained in place.',files=inventory),f,indent=2)
result=dict(checked_hash_count=len(checked),primary_reports_unchanged=primary,exported_wrapper_files=3,
            markdown_documents=len(docs),local_links=len(links),broken=broken,python_scripts_parsed=len(scripts),
            manifest=dict(path=str(inventory_path.relative_to(ROOT)),files=len(inventory),bytes=sum(r['bytes'] for r in inventory),sha256=digest(inventory_path)),
            rejected_versions_preserved=['mm-build-01','snapshot-replay-01','snapper-original-01 chronology superseded',
                                         'overnight-xe-control-01','overnight-marker-handoff-01','overnight-hierarchy-weight-01','overnight-recovery-state-01'],
            task_scope='Ready for final summary; unresolved clock root cause and hardware/kernel/boot experiments remain explicitly listed.')
with OUT.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert load(OUT)==result
print(json.dumps(result,indent=2))
