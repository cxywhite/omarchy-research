"""Compare retained evidence to its earlier manifest; record only explicit document updates."""
import datetime
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'validation/predeadline-integrity-0630.json';assert not OUT.exists()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
manifest_path=TASK/'validation/retained-evidence-manifest-01.json'
release=json.loads((TASK/'validation/release-ready-01.json').read_text(encoding='utf-8'))
assert sha(manifest_path)==release['manifest']['sha256']
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
missing=[];changed=[];unchanged=0
allowed={
 'experiments/system-followup-2026-12-06/analysis/overnight-handoff.md':'documented 05:38 and 06:08 handoff additions',
 'deliverables/2026-12-07/system-overnight-results/README.md':'links to execution overview and remaining-runtime contract'}
for item in manifest['files']:
    path=ROOT/item['path']
    if not path.exists():missing.append(item['path']);continue
    current=sha(path)
    if current==item['sha256']:unchanged+=1;continue
    relative=path.relative_to(ROOT).as_posix()
    changed.append(dict(path=relative,before=item['sha256'],after=current,expected_reason=allowed.get(relative)))
assert not missing,missing
assert all(item['expected_reason'] for item in changed),changed
# Verify the latest authorized versions from the last document validation snapshot.
last=json.loads((TASK/'validation/remaining-runtime-contract-01.json').read_text(encoding='utf-8'))
for name,digest in last['files'].items():assert sha(ROOT/name)==digest,name
audit=json.loads((TASK/'validation/overnight-cross-audit-02.json').read_text(encoding='utf-8'))
primary=[]
for name,info in audit['primary_reports_at_audit'].items():
    assert sha(ROOT/name)==info['sha256'];primary.append(name)
files=[];links=0;bad=[]
for folder in (ROOT/'deliverables/2026-12-07/system-overnight-results',ROOT/'deliverables/2026-12-06/system-experiment-results'):
    for path in sorted(folder.glob('*.md')):
        text=path.read_text(encoding='utf-8');files.append(dict(path=str(path.relative_to(ROOT)),sha256=sha(path)))
        for target in re.findall(r'\]\(([^)]+)\)',text):
            if '://' in target or target.startswith('#'):continue
            links+=1
            if not (path.parent/target.split('#')[0]).resolve().exists():bad.append(dict(file=str(path),target=target))
assert not bad,bad
record=dict(checked_at_beijing=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
            manifest_sha256=sha(manifest_path),manifest_entries=len(manifest['files']),unchanged=unchanged,
            missing=missing,expected_document_changes=changed,primary_reports_unchanged=primary,
            latest_handoff_and_readme_verified=True,current_report_files=files,local_links=links,broken_links=bad,
            scope='File integrity and references only; no experiments run and no virtual-machine or system settings changed.')
with OUT.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads(OUT.read_text(encoding='utf-8'))==record
print(json.dumps({k:v for k,v in record.items() if k!='current_report_files'},indent=2))
