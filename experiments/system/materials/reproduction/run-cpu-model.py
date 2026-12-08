"""Run a small, offline CPU llama-bench into a new output directory."""
from pathlib import Path
import argparse, hashlib, json, os, platform, shutil, subprocess
MODEL_HASH='74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--assets',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--threads',type=int,choices=[1,2,4],default=2)
 a=p.parse_args()
 if platform.system()!='Linux' or platform.machine() not in ('x86_64','AMD64'):raise SystemExit('Use Linux x86-64 for this recorded runtime')
 memory={s.split(':',1)[0]:s.split(':',1)[1].strip() for s in Path('/proc/meminfo').read_text().splitlines()}
 if int(memory['MemAvailable'].split()[0])<3*1024*1024:raise SystemExit('Require at least 3 GiB MemAvailable before this small test')
 assets=a.assets.expanduser().resolve();out=a.output.expanduser().resolve();model=assets/'qwen2.5-0.5b-instruct-q4-k-m.gguf';runtime=assets/'llama-b11046'
 h=hashlib.sha256()
 with model.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 if h.hexdigest()!=MODEL_HASH:raise SystemExit('Wrong model hash')
 out.mkdir(parents=False,exist_ok=False)
 env=os.environ.copy();env['LD_LIBRARY_PATH']=str(runtime)+(os.pathsep+env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
 cmd=[str(runtime/'llama-bench'),'--offline','-m',str(model),'-p','512','-n','64','-r','1','-t',str(a.threads),'-ngl','0','-dev','none','-fa','off','-lm','mmap','-lzm','off','--poll','0','-b','512','-ub','128','-ctk','f16','-ctv','f16','-o','json']
 # Probe only one manager property; never read the user's service environment.
 scope_bounded=False
 if shutil.which('systemd-run') and shutil.which('systemctl'):
  try:
   status=subprocess.run(['systemctl','--user','show','--property=Version','--value'],capture_output=True,timeout=10)
   if status.returncode==0:
    cmd=['systemd-run','--user','--scope','-p','MemoryMax=2G','-p','TasksMax=64','--']+cmd
    scope_bounded=True
  except (subprocess.TimeoutExpired,OSError):pass
 exit_code=None;error=None;timed_out=False
 try:
  with (out/'stdout.json').open('x',encoding='utf-8') as stdout,(out/'stderr.txt').open('x',encoding='utf-8') as stderr:
   run=subprocess.run(cmd,env=env,stdout=stdout,stderr=stderr,timeout=180)
   exit_code=run.returncode
 except subprocess.TimeoutExpired:
  exit_code=124;timed_out=True;error='Benchmark exceeded the 180-second subprocess timeout'
 except OSError as exc:
  exit_code=1;error=type(exc).__name__+': '+str(exc)
 finally:
  with (out/'invocation.json').open('x',encoding='utf-8') as f:
   json.dump({'argv':cmd,'exit_code':exit_code,'timed_out':timed_out,'error':error,'scope_bounded':scope_bounded,'timeout_seconds':180,'threads':a.threads,'model_sha256':MODEL_HASH,'kernel':platform.release()},f,indent=2)
 if exit_code:raise SystemExit(exit_code)
 data=json.loads((out/'stdout.json').read_text())
 if not isinstance(data,list) or not data:raise SystemExit('No benchmark records')
 print(json.dumps({'records':len(data),'status':'completed'}))
if __name__=='__main__':main()
