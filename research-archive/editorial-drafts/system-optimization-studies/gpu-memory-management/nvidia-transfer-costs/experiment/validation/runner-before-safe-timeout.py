import argparse,datetime,json,subprocess,sys,time,hashlib
from pathlib import Path
TASK=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('stage',choices=['pilot','formal']);a=p.parse_args()
out=TASK/'evidence'/a.stage;out.mkdir(exist_ok=False)
rows=[]
for size in (32,128):
 for repeat in range(1,2 if a.stage=='pilot' else 6):
  modes=['resident','roundtrip'] if repeat%2 else ['roundtrip','resident']
  for mode in modes:
   label=f'{a.stage}-{size}-r{repeat}-{mode}';began=datetime.datetime.now(datetime.timezone.utc).isoformat()
   r=subprocess.run([sys.executable,'-B',str(TASK/'scripts/guest-local-gpu.py'),str(size),mode],capture_output=True,text=True,timeout=60)
   rec=dict(started_utc=began,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)
   with (out/f'{label}.json').open('x',encoding='utf-8') as f:json.dump(rec,f,indent=2)
   assert r.returncode==0,(label,r.stdout,r.stderr)
   d=json.loads(r.stdout);d.update(label=label,repeat=repeat);rows.append(d)
   print(json.dumps({k:d[k] for k in ('label','wall_ms','cuda_stream_ms','compute_event_ms','correct','peak_gpu_allocated')}),flush=True)
   time.sleep(.8)
with (out/'results.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
