"""Collect explicit evidence files and derive per-case metrics without overwriting."""
import hashlib
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'analysis'
OUT.mkdir(exist_ok=True)
DEST=TASK/'evidence/guest-records-01'
DEST.mkdir(exist_ok=False)
labels=['followup-guest-mount-20261206-01','followup-guest-cgroup-20261206-01',
        'followup-guest-memory-20261206-01','followup-guest-cpu-timer-20261206-01',
        'followup-clock-context-20261206-01','followup-clock-percpu-20261206-01','followup-clock-active-20261206-01']
labels += [f'followup-{kind}-{high}-0{i}' for kind in ('memory','page') for high in (48,256) for i in (1,2,3)]
labels += [f'followup-tree-20261206-0{i}' for i in (1,2,3)]
labels += [f'followup-rpc-budget-0{i}' for i in (1,2,3)]
manifest={}
records={}
for label in labels:
    src=LAB/(label+'.json');dst=DEST/src.name
    raw=src.read_bytes()
    with dst.open('xb') as f:f.write(raw)
    assert dst.read_bytes()==raw
    manifest[label]=dict(source=str(src.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
    records[label]=json.loads(raw)
    assert records[label]['exit_code']==0,label

def stdout(label):return json.loads(records[label]['stdout'])
page=[]
for high in (48,256):
    for i in (1,2,3):
        label=f'followup-page-{high}-0{i}'
        r=stdout(label)
        page.append(dict(label=label,high_mib=high,round=i,seconds=r['seconds'],pages=r['pages_written_and_verified'],
                         checksum=r['checksum'],high_events=r['after']['events']['high']-r['before']['events']['high'],
                         oom=r['after']['events']['oom']-r['before']['events']['oom'],
                         psi_full_seconds=(r['after']['psi']['full']-r['before']['psi']['full'])/1e6,
                         swap_after_mib=r['after']['swap']/2**20,cgroup=r['cgroup']))
        assert r['checksum']==r['expected_checksum']==2013440
rpc=[]
for i in (1,2,3):
    label=f'followup-rpc-budget-0{i}'
    for case in stdout(label):
        r=json.loads(case['stdout']);s=r['executor']
        rpc.append(dict(label=label,round=i,client_high_mib=case['client_high'],server_high_mib=case['server_high'],
                        client_cgroup=r['cgroup'],server_cgroup=s['cgroup'],checksum=s['checksum'],
                        server_high_events=s['after']['events']['high']-s['before']['events']['high'],
                        server_psi_seconds=(s['after']['psi']['full']-s['before']['psi']['full'])/1e6,
                        client_events_unchanged=r['events_before']==r['events_after'],server_seconds=s['seconds']))
        assert s['checksum']==1856
memory_summary=[]
for high in (48,256):
    rows=[r for r in page if r['high_mib']==high]
    memory_summary.append(dict(high_mib=high,rounds=len(rows),median_seconds=statistics.median(r['seconds'] for r in rows),
                              median_psi_seconds=statistics.median(r['psi_full_seconds'] for r in rows),
                              min_high_events=min(r['high_events'] for r in rows),max_high_events=max(r['high_events'] for r in rows),
                              oom_events=sum(r['oom'] for r in rows)))
historical_path=ROOT/'experiments/community-system-tests-2026-12-04/analysis/paired-throughput-final-01/rounds.json'
historical=json.loads(historical_path.read_text(encoding='utf-8'))
assert len(historical)==12
cpu_reused=[]
for machine in ('omarchy4g','arch4g'):
    for weight in (100,20):
        rows=[r for r in historical if r['machine']==machine and r['weight']==weight]
        assert len(rows)==3 and all(r['host_low_memory_samples']==0 for r in rows)
        cpu_reused.append(dict(machine=machine,weight=weight,rounds=3,
                              foreground_share=statistics.median(r['fg_cpu_share_percent'] for r in rows),
                              foreground_blocks=statistics.median(r['fg_blocks_s'] for r in rows),
                              background_blocks=statistics.median(r['bg_blocks_s'] for r in rows)))
summary=dict(guest_evidence=manifest,page_memory_rows=page,page_memory_summary=memory_summary,rpc_rows=rpc,
             process_trees=[stdout(f'followup-tree-20261206-0{i}') for i in (1,2,3)],
             timer=stdout('followup-guest-cpu-timer-20261206-01'),
             timer_per_cpu=stdout('followup-clock-percpu-20261206-01'),timer_active=stdout('followup-clock-active-20261206-01'),
             reused_cpu=dict(source=str(historical_path.relative_to(ROOT)),sha256=hashlib.sha256(historical_path.read_bytes()).hexdigest(),rows=cpu_reused))
target=OUT/'run-summary-01.json'
with target.open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2)
assert json.loads(target.read_text(encoding='utf-8'))==summary
print(json.dumps(dict(page_memory_summary=memory_summary,rpc_rows=rpc,cpu_reused=cpu_reused),indent=2))
