"""Archive package-guard classification, wrapper argv and actual scope paths."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-08';OUT.mkdir(exist_ok=False)
records={};sources={}
for label in ('overnight-batch08-preflight','overnight-transaction-wrapper-01','overnight-scope-placement-01'):
    p=LAB/f'{label}.json';raw=p.read_bytes()
    with (OUT/p.name).open('xb') as f:f.write(raw)
    assert (OUT/p.name).read_bytes()==raw
    records[label]=json.loads(raw);assert records[label]['exit_code']==0
    sources[label]=dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
guard_path=TASK/'evidence/overnight-pacman-guard-01/results.json';guard=json.loads(guard_path.read_text())
assert len(guard['cases'])==14
for path,digest in guard['sources'].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest
wrapper=json.loads(records['overnight-transaction-wrapper-01']['stdout'])
assert len(wrapper['cases'])==3 and all(c['actual_argv']==c['expected_argv'] for c in wrapper['cases'])
source=ROOT/'research-basecamp-omarchy-20261130/bin/omarchy-update-pacman'
assert hashlib.sha256(source.read_bytes()).hexdigest()==wrapper['source_sha256']
placements=json.loads(records['overnight-scope-placement-01']['stdout']);assert len(placements)==6
for r in placements:
    expected='/system.slice/' if r['mode']=='system' else '/user.slice/'
    assert r['process']['cgroup'].startswith(expected) and r['exit_code']==0
    assert r['process']['memory_max']==str(64*2**20) and r['process']['pids_max']=='16'
result=dict(guest_sources=sources,guard_source=dict(path=str(guard_path.relative_to(TASK)),sha256=hashlib.sha256(guard_path.read_bytes()).hexdigest()),
            guard_cases=[dict(id=r['id'],command=r['command'],internal=r['internal'],override=r['override'],exit_code=r['exit_code']) for r in guard['cases']],
            wrapper_cases=wrapper['cases'],scope_placements=placements,
            scope_test='Benign Python probe only; no package transaction, user-manager reexec, reboot or persistence test.')
with (TASK/'analysis/overnight-batch-08.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads((TASK/'analysis/overnight-batch-08.json').read_text())==result
print(json.dumps(dict(guard_cases=14,wrapper_cases=3,scope_runs=6,source_hashes_verified=True),indent=2))
