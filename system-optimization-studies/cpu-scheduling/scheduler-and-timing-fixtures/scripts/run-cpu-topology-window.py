"""Fixed three-scenario window with resource gates and raw quality metrics."""
import argparse
import datetime
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('window',type=int,choices=(1,2,3));a=p.parse_args()
sequence={1:['S0','S10','MIX'],2:['MIX','S10','S0'],3:['S10','S0','MIX']}[a.window]
OUT=TASK/'evidence'/f'overnight-topology-window-{a.window:02}';OUT.mkdir(exist_ok=False)
sample=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']
deadline=datetime.datetime(2026,12,7,7,tzinfo=datetime.timezone(datetime.timedelta(hours=8)));rows=[]
for scenario in sequence:
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)));assert now<deadline
    gate=sample();assert gate['available_bytes']>4*2**30
    label=f'overnight-topology-{scenario.lower()}-r{a.window}'
    cmd=[sys.executable,'-B',str(ROOT/'experiments/cross-system-lab-2026-12-04/scripts/lab-ssh.py'),label,'--port','22404',
         '--timeout','35','--script',str(TASK/'scripts/overnight-cpu-topology.py'),'--command',f'env SCENARIO={scenario} python -B -']
    r=subprocess.run(cmd,capture_output=True,text=True)
    with (OUT/f'{label}-host.json').open('x',encoding='utf-8') as f:json.dump(dict(now=now.isoformat(),host=gate,runner_exit=r.returncode,runner_stderr=r.stderr),f,indent=2)
    assert r.returncode==0,(r.stdout,r.stderr)
    raw=json.loads((ROOT/'experiments/cross-system-lab-2026-12-04/evidence'/f'{label}.json').read_text(encoding='utf-8'))
    data=json.loads(raw['stdout']);b=data['before'];c=data['after']
    cpu={ident['role']:(end['schedstat'][0]-begin['schedstat'][0])/1e9 for ident,begin,end in zip(data['identities'],b['tasks'],c['tasks'])}
    group_total=sum((v['values']['usage_usec']-b['groups'][k]['values']['usage_usec'])/1e6 for k,v in c['groups'].items())
    total=sum(cpu.values());discrepancy=abs(group_total-total)/total
    boundaries=[(s['started']-s['planned'])*1000 for s in (b,c)];duration=c['started']-b['started']
    quality=max(boundaries)<100 and abs(duration-8)/8<.02 and discrepancy<.02
    row=dict(label=label,scenario=scenario,repeat=a.window,cpu_seconds=cpu,shares={k:100*v/total for k,v in cpu.items()},
             group_total=group_total,window_seconds=duration,boundary_ms=boundaries,read_ms=[(s['completed']-s['started'])*1000 for s in (b,c)],account_discrepancy=discrepancy,quality=quality)
    rows.append(row)
    with (OUT/f'{label}-metrics.json').open('x',encoding='utf-8') as f:json.dump(row,f,indent=2)
    print(json.dumps(row),flush=True)
with (OUT/'results.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
