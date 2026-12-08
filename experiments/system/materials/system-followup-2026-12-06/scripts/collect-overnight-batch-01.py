"""Preserve first overnight batch and compute diagnostics from every raw sample."""
import hashlib
import json
import math
from pathlib import Path
import runpy

ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-01';OUT.mkdir(exist_ok=False)
labels=['overnight-readonly-preflight-01','overnight-timer-matrix-01','overnight-cpu-share-pilot-01',
        'overnight-interrupt-probe-01','overnight-event-wakeup-01','overnight-event-service-pilot-01']
records={};sources={}
for label in labels:
    source=LAB/(label+'.json');raw=source.read_bytes()
    with (OUT/source.name).open('xb') as f:f.write(raw)
    records[label]=json.loads(raw)
    assert records[label]['exit_code']==0
    sources[label]=dict(path=str(source.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
def result(label):return json.loads(records[label]['stdout'])
def percentile95(values):return sorted(values)[math.ceil(len(values)*.95)-1]
timer=[]
for r in result('overnight-timer-matrix-01')['rows']:
    timer.append(dict(mode=r['mode'],slack_ns=r['slack_ns'],p95_ms=r['p95_ms'],
                      runqueue_ms=r['schedstat_delta'][1]/1e6,cpu_seconds=r['cpu_seconds'],
                      clock_difference_us=abs(r['wall_seconds']-r['raw_clock_seconds'])*1e6))
share=[]
for r in result('overnight-cpu-share-pilot-01'):
    workers=[r['foreground'],*r['background']]
    total=sum(w['cpu_seconds'] for w in workers)
    share.append(dict(weight=r['background_weight'],nice=r['background_nice'],
                      foreground_share_percent=100*r['foreground']['cpu_seconds']/total,
                      worst_start_lateness_ms=max(w['start_lateness_ms'] for w in workers),
                      cpu_seconds_total=total,elapsed_max=max(w['elapsed'] for w in workers),
                      max_cpu_schedstat_diff_ms=max(abs(w['cpu_seconds']-w['schedstat_delta'][0]/1e9)*1000 for w in workers)))
event=[]
for r in result('overnight-event-wakeup-01'):
    event.append({k:r[k] for k in ('producer_cpu','consumer_cpu','delivery_p95_ms','send_p95_ms')})
service=[]
for r in result('overnight-event-service-pilot-01'):
    q=r['foreground']['requests'][20:]
    service.append(dict(weight=r['background_weight'],nice=r['background_nice'],analysed_requests=len(q),
                        response_p95_ms=percentile95([(x['completed']-x['sent'])*1000 for x in q]),
                        queue_p95_ms=percentile95([(x['started']-x['sent'])*1000 for x in q]),
                        generation_p95_ms=percentile95([(x['sent']-x['target'])*1000 for x in q]),
                        generation_max_ms=max((x['sent']-x['target'])*1000 for x in q),
                        foreground_cpu_seconds=r['foreground']['cpu_seconds'],background_blocks=sum(x['blocks'] for x in r['background'])))
log_path=ROOT/'experiments/cross-system-lab-2026-12-04/machines/Arch-Comparison-20261204/Logs/VBox.log'
log=log_path.read_bytes()
excerpt=[line for line in log.decode('utf-8','replace').splitlines()
         if any(x in line for x in ('Attempting fall back to NEM','HypervisorPresent is TRUE','CpuExecutionCap','NEMR3Init','TM:'))]
with (OUT/'virtualbox-timer-context.json').open('x',encoding='utf-8') as f:
    json.dump(dict(source=str(log_path.relative_to(ROOT)),sha256_at_read=hashlib.sha256(log).hexdigest(),lines=excerpt),f,indent=2)
host=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']()
record=dict(sources=sources,timer=timer,continuous_share_pilot=share,event_delivery=event,event_service=service,
            host_snapshot=host,formal_cpu_matrix_started=False,
            interpretation='Reducing per-process timer slack did not resolve delay. Cross-CPU pipe delivery was faster without competing work; event service under competition still had long queue delays. Continuous pilot had startup skew. Keep all as diagnostics.')
target=TASK/'analysis/overnight-batch-01.json'
with target.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads(target.read_text())==record
print(json.dumps(record,indent=2))
