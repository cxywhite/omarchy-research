import argparse,datetime,json,subprocess,sys,time,hashlib
from pathlib import Path
TASK=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('stage',choices=['native-pilot','native-pilot-02','native-formal']);a=p.parse_args()
out=TASK/'evidence'/a.stage;out.mkdir(exist_ok=False)
rows=[]
for size in (32,128):
 for repeat in range(1,2 if 'pilot' in a.stage else 6):
  modes=['resident','roundtrip'] if repeat%2 else ['roundtrip','resident']
  for mode in modes:
   label=f'{a.stage}-{size}-r{repeat}-{mode}';began=datetime.datetime.now(datetime.timezone.utc).isoformat()
   process=subprocess.Popen([sys.executable,'-B',str(TASK/'scripts/driver-probe.py'),str(size),mode],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   try:
    stdout,stderr=process.communicate(timeout=60)
   except subprocess.TimeoutExpired as exc:
    with (out/f'{label}-timeout.json').open('x',encoding='utf-8') as f:json.dump(dict(pid=process.pid,reason='No automatic termination; stop new load and inspect read-only',partial_stdout=str(exc.stdout),partial_stderr=str(exc.stderr)),f,indent=2)
    raise
   r=subprocess.CompletedProcess(process.args,process.returncode,stdout,stderr)
   rec=dict(started_utc=began,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)
   with (out/f'{label}.json').open('x',encoding='utf-8') as f:json.dump(rec,f,indent=2)
   assert r.returncode==0,(label,r.stdout,r.stderr)
   d=json.loads(r.stdout);d.update(label=label,repeat=repeat);rows.append(d)
   print(json.dumps({k:d[k] for k in ('label','wall_ms','cuda_stream_ms','compute_event_ms','correct','test_gpu_bytes')}),flush=True)
   time.sleep(.8)
with (out/'results.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
