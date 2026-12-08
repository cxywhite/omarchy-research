import json,runpy,subprocess,sys
from pathlib import Path
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
sample=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']
out=TASK/'evidence/variation-diagnostic';out.mkdir(exist_ok=False)
rows=[]
for repeat in (1,2):
 gate=sample();assert gate['available_bytes']>4*2**30
 label=f'cpu-nice-variation-diagnostic-r{repeat}'
 r=subprocess.run([sys.executable,'-B',str(ROOT/'experiments/cross-system-lab-2026-12-04/scripts/lab-ssh.py'),label,'--port','22404','--timeout','50','--script',str(TASK/'scripts/guest-diagnostic.py'),'--command','env BG_WEIGHT=100 NICE_LAYOUT=mixed python -B -'],capture_output=True,text=True)
 with (out/f'{label}-host.json').open('x',encoding='utf-8') as f:json.dump(dict(host=gate,exit=r.returncode,stderr=r.stderr),f,indent=2)
 assert r.returncode==0,(r.stdout[:1000],r.stderr)
 raw=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'/f'{label}.json'
 with (out/f'{label}-raw.json').open('xb') as f:f.write(raw.read_bytes())
 d=json.loads(json.loads(raw.read_text())['stdout']);windows=[]
 for b,e in zip(d['windows'],d['windows'][1:]):
  cpu=[(v['schedstat'][0]-u['schedstat'][0])/1e9 for u,v in zip(b['tasks'],e['tasks'])]
  windows.append(dict(shares=[v/sum(cpu)*100 for v in cpu],cpu_seconds=cpu,duration=e['started']-b['started'],boundary_ms=[(v['started']-v['planned'])*1000 for v in (b,e)]))
 row=dict(repeat=repeat,windows=windows);rows.append(row);print(json.dumps(row),flush=True)
with (out/'results.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
