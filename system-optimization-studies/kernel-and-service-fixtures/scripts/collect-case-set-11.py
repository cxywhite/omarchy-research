"""Preserve read-only scheduler settings and accepted recovery-state retest."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-11';OUT.mkdir(exist_ok=False)
label='overnight-sched-settings-readonly-02';source=LAB/f'{label}.json';raw=source.read_bytes()
with (OUT/source.name).open('xb') as f:f.write(raw)
assert (OUT/source.name).read_bytes()==raw
settings=json.loads(raw);assert settings['exit_code']==0
values=json.loads(settings['stdout'])
base_slice=next(r['text'] for r in values if r['path']=='/sys/kernel/debug/sched/base_slice_ns')
assert int(base_slice)==2100000
recovery_path=TASK/'evidence/overnight-recovery-state-02/results.json'
recovery=json.loads(recovery_path.read_text(encoding='utf-8'))
assert recovery['exit_code']==0 and len(recovery['cases'])==14
for path,digest in recovery['sources'].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest
cases={(r['case'],r['version']):r for r in recovery['cases']}
assert cases['single-node-recovered','before-8220']['remaining_failures']==1
assert cases['single-node-recovered','after-8220']['remaining_failures']==0
assert cases['single-node-hopeless','before-8220']['remaining_failures']==16
record=dict(scheduler=dict(source=str(source.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest(),values=values),
            recovery=dict(source=str(recovery_path.relative_to(TASK)),sha256=hashlib.sha256(recovery_path.read_bytes()).hexdigest(),cases=recovery['cases']),
            superseded='overnight-recovery-state-01 supplied hopeless independently of failure count; retest02 uses original MAX_RECLAIM_RETRIES16 predicate and original clear helper.')
with (TASK/'analysis/overnight-batch-11.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads((TASK/'analysis/overnight-batch-11.json').read_text())==record
print(json.dumps(dict(base_slice_ns=int(base_slice),recovery_state_outputs=14,source_hashes_verified=True),indent=2))
