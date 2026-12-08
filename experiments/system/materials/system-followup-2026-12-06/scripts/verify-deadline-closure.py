"""Final deadline audit: no experiments, deletions, VM lifecycle or configuration changes."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import runpy
import tomllib

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
OUTPUT=TASK/'validation/deadline-closure-0700.json';assert not OUTPUT.exists()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text(encoding='utf-8'))
deadline=datetime.datetime(2026,12,7,7,tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
now=datetime.datetime.now(deadline.tzinfo);assert now>=deadline
automation_path=Path('<host-user-home>/.codex/automations/fba6fe15-c1c4-81ca-5e4b-62d47e120a9d/automation.toml')
automation=tomllib.loads(automation_path.read_text(encoding='utf-8'))
assert automation['status']=='PAUSED'
assert automation['target_thread_id']=='ba56f4f3-af40-a82d-c82a-46d5501f4699'
source=ROOT/'experiments/cross-system-lab-2026-12-04/evidence/overnight-deadline-0700-closure.json'
guest=load(source);assert guest['exit_code']==0
folder=TASK/'evidence/deadline-closure-0700';folder.mkdir(exist_ok=False)
copy=folder/source.name
with copy.open('xb') as f:f.write(source.read_bytes())
assert sha(copy)==sha(source)

manifest=load(TASK/'validation/retained-evidence-manifest-01.json')
allowed={
 'experiments/system-followup-2026-12-06/analysis/overnight-handoff.md':'documented continuation and cutoff notes',
 'deliverables/2026-12-07/system-overnight-results/README.md':'new document links and confirmed cutoff status',
 'deliverables/2026-12-06/system-experiment-results/execution-status.md':'cutoff notice; experiment coverage unchanged'}
missing=[];changes=[];unchanged=0
for r in manifest['files']:
    p=ROOT/r['path']
    if not p.exists():missing.append(r['path']);continue
    current=sha(p)
    if current==r['sha256']:unchanged+=1;continue
    relative=p.relative_to(ROOT).as_posix()
    changes.append(dict(path=relative,old_sha256=r['sha256'],new_sha256=current,reason=allowed.get(relative)))
assert not missing and all(r['reason'] for r in changes),(missing,changes)
audit=load(TASK/'validation/overnight-cross-audit-02.json')
primary={}
for name,value in audit['primary_reports_at_audit'].items():
    assert sha(ROOT/name)==value['sha256'],name
    primary[name]=value
for name,digest in audit['checked_hashes'].items():assert sha(ROOT/name)==digest,name

docs=[];links=[];broken=[]
for directory in (ROOT/'deliverables/2026-12-07/system-overnight-results',ROOT/'deliverables/2026-12-06/system-experiment-results'):
    for p in sorted(directory.glob('*.md')):
        text=p.read_text(encoding='utf-8');docs.append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p)))
        for target in re.findall(r'\]\(([^)]+)\)',text):
            if '://' in target or target.startswith('#'):continue
            resolved=(p.parent/target.split('#')[0]).resolve();links.append(str(resolved))
            if resolved!=OUTPUT.resolve() and not resolved.exists():broken.append(dict(file=str(p),target=target))
assert not broken,broken
host=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']()
record=dict(checked_at_beijing=now.isoformat(),deadline=deadline.isoformat(),new_experiments_after_deadline=False,
            automation=dict(id=automation['id'],status=automation['status'],schedule_retained=automation['rrule'],definition_sha256=sha(automation_path)),
            guest_closure=dict(source=str(source.relative_to(ROOT)),copy=str(copy.relative_to(ROOT)),sha256=sha(copy),stdout=guest['stdout']),
            host_readonly_sample=host,virtual_machine='Existing isolated Arch guest remains running; no lifecycle action taken',
            retained_manifest=dict(entries=len(manifest['files']),unchanged=unchanged,missing=missing,expected_document_changes=changes),
            primary_reports_unchanged=primary,source_and_record_hashes_rechecked=len(audit['checked_hashes']),
            report_documents=docs,local_links=len(links),broken_links=broken,
            delivered='Eleven experiment/diagnosis batches, analyses, scripts, raw outputs, exclusion ledger and integration mapping',
            remaining=['Periodic wakeup final root cause','Matched-kernel path/performance measurements','Physical Xe reclaim','Real boot recovery and manager-reexec transaction survival'])
with OUTPUT.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2,ensure_ascii=False)
assert load(OUTPUT)==record
assert all(Path(p).exists() for p in links)
print(json.dumps(dict(automation=record['automation'],retained_entries=len(manifest['files']),unchanged=unchanged,
                      missing=missing,expected_document_changes=len(changes),primary_reports_unchanged=len(primary),
                      local_links=len(links),broken=broken,guest_exit=guest['exit_code'],remaining=record['remaining']),ensure_ascii=False,indent=2))
