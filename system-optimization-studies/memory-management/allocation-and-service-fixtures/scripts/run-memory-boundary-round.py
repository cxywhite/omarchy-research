"""Run one bounded registered round and preserve host resource gates."""
import argparse
import datetime
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('round',type=int,choices=(1,2,3));a=p.parse_args()
sequence=[(16,48),(16,96),(32,48),(32,96),(48,48),(48,96),(64,48),(64,96)]
if a.round==2:sequence.reverse()
if a.round==3:sequence=[(48,96),(32,48),(64,96),(16,48),(64,48),(16,96),(48,48),(32,96)]
OUT=TASK/'evidence'/f'overnight-memory-boundary-round-{a.round:02}'
OUT.mkdir(exist_ok=False)
sample=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']
runner=ROOT/'experiments/cross-system-lab-2026-12-04/scripts/lab-ssh.py'
script=TASK/'scripts/overnight-memory-boundary.py'
gates=[]
deadline=datetime.datetime(2026,12,7,7,tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
for work,high in sequence:
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    assert now<deadline,now.isoformat()
    gate=sample();gates.append(dict(work=work,high=high,time=now.isoformat(),host=gate))
    assert gate['available_bytes']>4*2**30,gate
    label=f'overnight-mem-w{work}-h{high}-r{a.round}'
    command=f'systemd-run --user --scope -p MemoryHigh={high}M -p MemoryMax=256M -p TasksMax=32 -- /usr/bin/env WORK_MIB={work} HIGH_MIB={high} /usr/bin/python -B -'
    r=subprocess.run([sys.executable,'-B',str(runner),label,'--port','22404','--timeout','60','--script',str(script),'--command',command],capture_output=True,text=True)
    with (OUT/f'{label}-runner.json').open('x',encoding='utf-8') as f:json.dump(dict(exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr),f,indent=2)
    with (OUT/f'{label}-host.json').open('x',encoding='utf-8') as f:json.dump(gates[-1],f,indent=2)
    assert r.returncode==0,(label,r.stdout,r.stderr)
    result=json.loads((ROOT/'experiments/cross-system-lab-2026-12-04/evidence'/f'{label}.json').read_text(encoding='utf-8'))
    row=json.loads(result['stdout'])
    print(json.dumps(dict(label=label,elapsed=row['elapsed_seconds'],high_events=row['after']['events']['high'],
                          psi_seconds=row['after']['psi']['full']/1e6,checksum=row['checksum'])),flush=True)
with (OUT/'resource-gates.json').open('x',encoding='utf-8') as f:json.dump(gates,f,indent=2)
