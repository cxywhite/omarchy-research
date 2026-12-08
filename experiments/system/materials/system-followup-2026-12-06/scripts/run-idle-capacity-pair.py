"""Run one fixed A/B no-competition pair with per-case resource gates."""
import argparse
import datetime
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('pair',type=int,choices=(1,2,3));a=p.parse_args()
order=[(100,0),(20,10)] if a.pair!=2 else [(20,10),(100,0)]
OUT=TASK/'evidence'/f'overnight-idle-capacity-pair-{a.pair:02}';OUT.mkdir(exist_ok=False)
sample=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample'];rows=[]
deadline=datetime.datetime(2026,12,7,7,tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
for weight,nice in order:
    assert datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))<deadline
    gate=sample();assert gate['available_bytes']>4*2**30
    label=f'overnight-idle-w{weight}-n{nice}-r{a.pair}'
    command=[sys.executable,'-B',str(ROOT/'experiments/cross-system-lab-2026-12-04/scripts/lab-ssh.py'),label,'--port','22404',
             '--timeout','35','--script',str(TASK/'scripts/overnight-idle-capacity.py'),'--command',f'env TEST_WEIGHT={weight} TEST_NICE={nice} python -B -']
    r=subprocess.run(command,capture_output=True,text=True)
    with (OUT/f'{label}-host.json').open('x',encoding='utf-8') as f:json.dump(dict(gate=gate,runner_exit=r.returncode,runner_stderr=r.stderr),f,indent=2)
    assert r.returncode==0,(r.stdout,r.stderr)
    raw=json.loads((ROOT/'experiments/cross-system-lab-2026-12-04/evidence'/f'{label}.json').read_text(encoding='utf-8'));data=json.loads(raw['stdout'])
    b,c=data['before'],data['after'];cpu=(c['tasks'][0]['schedstat'][0]-b['tasks'][0]['schedstat'][0])/1e9
    cg=data['identity']['cgroup'];group=(c['groups'][cg]['values']['usage_usec']-b['groups'][cg]['values']['usage_usec'])/1e6
    throttled=c['groups'][cg]['values']['nr_throttled']-b['groups'][cg]['values']['nr_throttled'];duration=c['started']-b['started']
    boundary=[(s['started']-s['planned'])*1000 for s in (b,c)];error=abs(group-cpu)/cpu
    row=dict(label=label,weight=weight,nice=nice,pair=a.pair,cpu_seconds=cpu,window_seconds=duration,cpu_utilization_percent=cpu/duration*100,
             nr_throttled_delta=throttled,boundary_ms=boundary,read_ms=[(s['completed']-s['started'])*1000 for s in (b,c)],account_discrepancy=error,
             quality=max(boundary)<100 and abs(duration-8)/8<.02 and error<.02)
    rows.append(row)
    with (OUT/f'{label}-metrics.json').open('x',encoding='utf-8') as f:json.dump(row,f,indent=2)
    print(json.dumps(row),flush=True)
with (OUT/'results.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
