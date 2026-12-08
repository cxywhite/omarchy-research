"""One fixed four-condition window with host gates and retained all-sample quality checks."""
import argparse
import datetime
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('window',type=int,choices=(1,2,3));a=p.parse_args()
orders={1:[(100,0),(20,0),(20,10),(100,10)],2:[(100,10),(20,10),(20,0),(100,0)],3:[(20,0),(100,0),(100,10),(20,10)]}
OUT=TASK/'evidence'/f'overnight-cpu-formal-window-{a.window:02}';OUT.mkdir(exist_ok=False)
sample=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']
deadline=datetime.datetime(2026,12,7,7,tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
rows=[]
for weight,nice in orders[a.window]:
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)));assert now<deadline
    gate=sample();assert gate['available_bytes']>4*2**30
    label=f'overnight-cpu-w{weight}-n{nice}-r{a.window}'
    cmd=[sys.executable,'-B',str(ROOT/'experiments/cross-system-lab-2026-12-04/scripts/lab-ssh.py'),label,
         '--port','22404','--timeout','35','--script',str(TASK/'scripts/overnight-cpu-observer-formal.py'),
         '--command',f'env TEST_WEIGHT={weight} TEST_NICE={nice} python -B -']
    result=subprocess.run(cmd,capture_output=True,text=True)
    with (OUT/f'{label}-host.json').open('x',encoding='utf-8') as f:json.dump(dict(now=now.isoformat(),host=gate,runner_exit=result.returncode,runner_stderr=result.stderr),f,indent=2)
    assert result.returncode==0,(result.stdout,result.stderr)
    raw=json.loads((ROOT/'experiments/cross-system-lab-2026-12-04/evidence'/f'{label}.json').read_text(encoding='utf-8'))
    r=json.loads(raw['stdout'])[0];before,after=r['before'],r['after']
    cpu=[(b['schedstat'][0]-c['schedstat'][0])/1e9 for b,c in zip(after['tasks'],before['tasks'])]
    group_total=sum((v['values']['usage_usec']-before['groups'][k]['values']['usage_usec'])/1e6 for k,v in after['groups'].items())
    boundary=[(s['started']-s['planned'])*1000 for s in (before,after)]
    read_ms=[(s['completed']-s['started'])*1000 for s in (before,after)]
    duration=after['started']-before['started'];discrepancy=abs(group_total-sum(cpu))/sum(cpu)
    quality=max(boundary)<100 and abs(duration-8)/8<.02 and discrepancy<.02
    row=dict(label=label,weight=weight,nice=nice,repeat=a.window,cpu_seconds=cpu,foreground_share_percent=100*cpu[0]/sum(cpu),
             group_total=group_total,window_seconds=duration,boundary_ms=boundary,read_ms=read_ms,account_discrepancy=discrepancy,quality=quality)
    rows.append(row)
    with (OUT/f'{label}-metrics.json').open('x',encoding='utf-8') as f:json.dump(row,f,indent=2)
    print(json.dumps(row),flush=True)
with (OUT/'results.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
