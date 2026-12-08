"""Validate deliverable links, source immutability and saved result counts."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
DELIVERY=ROOT/'deliverables/2026-12-06/system-experiment-results'
OUT=TASK/'validation'
OUT.mkdir(exist_ok=True)
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
checks={}
docs=list(DELIVERY.glob('*.md'))+[TASK/'README.md',TASK/'analysis/case-records.md',TASK/'analysis/troubleshooting.md']
broken=[];links=0
for doc in docs:
    text=doc.read_text(encoding='utf-8')
    assert '灵矶' not in text and '灵机' not in text,doc
    for link in re.findall(r'\]\(([^)]+)\)',text):
        if '://' in link or link.startswith('#'):continue
        relative=link.split('#')[0]
        if not relative:continue
        target=(doc.parent/relative).resolve();links+=1
        if not target.exists():broken.append(dict(file=str(doc.relative_to(ROOT)),link=link))
checks['local_links']=dict(count=links,broken=broken)
assert not broken,broken
for script in (TASK/'scripts').glob('*.py'):ast.parse(script.read_text(encoding='utf-8'),filename=str(script))
checks['python_syntax']='parsed all local scripts without execution'

migration=load(TASK/'evidence/migration-run-01/results.json')
assert sha(ROOT/migration['source'])==migration['source_sha256']
assert len(migration['cases'])==7 and all(c['all_checks'] for c in migration['cases'])
checks['migration']=dict(cases=7,calls=14,source_hash_unchanged=True)
kernel=load(TASK/'evidence/kernel-boundaries-01/results.json')
assert len(kernel['cases'])==37 and kernel['exit_code']==0
for path,hash_ in kernel['sources'].items():assert sha(ROOT/path)==hash_,path
checks['kernel_boundaries']=dict(cases=37,source_hashes_unchanged=True)
compiled=load(TASK/'evidence/compiled-fixtures-01/results.json')
for path,hash_ in compiled['files'].items():assert sha(TASK/path)==hash_,path
assert compiled['selftest_exit']==73 and compiled['mm_exit']==compiled['oomd_exit']==0
checks['mm']=dict(classifications=6144,request_batches=10000,negative_selftest=73)
snapshot=load(TASK/'evidence/snapshot-input-review-01/results.json')
assert len(snapshot['number_cases'])==15 and len(snapshot['timeline_cases'])==4
assert all(c['actual']==c['expected'] and c['exit_code']==0 for c in snapshot['number_cases'])
assert all(c['selected']==c['expected'] and c['exit_code']==0 for c in snapshot['timeline_cases'])
checks['snapshots']=dict(number_cases=15,timeline_cases=4)
pressure=load(TASK/'evidence/pressure-state-original-01/results.json')
assert pressure['exit_code']==0 and len(pressure['cases'])==28
checks['pressure_state']=dict(outputs=28,policies=2)
summary=load(TASK/'analysis/run-summary-01.json')
for label,info in summary['guest_evidence'].items():
    assert sha(ROOT/info['source'])==info['sha256']
    assert sha(TASK/'evidence/guest-records-01'/f'{label}.json')==info['sha256']
assert len(summary['page_memory_rows'])==6
assert all(r['checksum']==2013440 and r['oom']==0 for r in summary['page_memory_rows'])
assert all(r['high_events']>0 for r in summary['page_memory_rows'] if r['high_mib']==48)
assert all(r['high_events']==0 for r in summary['page_memory_rows'] if r['high_mib']==256)
checks['guest']=dict(page_rounds=6,rpc_rounds=6,process_tree_rounds=3,copies_verified=len(summary['guest_evidence']))
additional=load(TASK/'analysis/additional-results-01.json')
assert len(additional['service_children'])==3
checks['service_child']=dict(rounds=3,digest=additional['expected_digest'])
for r in additional['service_children']:
    assert sha(TASK/'evidence/guest-records-01'/f"{r['label']}.json")==r['source_sha256']
    assert r['weight']==20 and r['nice']==10 and r['high_events']>0

backup=TASK/'backups/design-entry-before-update'
diff=[]
for name in ('README.md','experiment-plan.md','community-grounded-plan.md'):
    old=(backup/name).read_text(encoding='utf-8').splitlines(keepends=True)
    current=(ROOT/'deliverables/2026-12-06/system-experiment-design'/name).read_text(encoding='utf-8').splitlines(keepends=True)
    diff.extend(difflib.unified_diff(old,current,fromfile='before/'+name,tofile='after/'+name))
with (OUT/'design-entry.diff').open('x',encoding='utf-8') as f:f.write(''.join(diff))
checks['report_files']={str(p.relative_to(ROOT)):sha(p) for p in docs}
target=OUT/'delivery-validation-01.json'
with target.open('x',encoding='utf-8') as f:json.dump(checks,f,indent=2,ensure_ascii=False)
assert load(target)==checks
print(json.dumps(checks,indent=2,ensure_ascii=False))
