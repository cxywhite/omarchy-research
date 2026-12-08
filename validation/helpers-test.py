"""Isolated helper regression checks; no real models, downloads or accounts.
All files are preserved in a new --output directory. Only owned loopback fixture
servers are started and closed. No historical experiment is executed.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock
import argparse,contextlib,hashlib,importlib.util,io,json,os,subprocess,sys,threading

ROOT=Path(__file__).resolve().parents[1]
AGENT=ROOT/'experiments/agent/materials/verify-local-model-tool.py'
CPU=ROOT/'experiments/system/materials/reproduction/run-cpu-model.py'
KEY='synthetic-helper-fixture-key'

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  self.server.received+=1
  self.send_response(503);self.end_headers()
 def do_POST(self):
  self.server.received+=1
  self.server.auth_ok=self.server.auth_ok and self.headers.get('Authorization')=='Bearer '+KEY
  body=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
  if self.server.mode=='redirect':
   self.send_response(302);self.send_header('Location',self.server.redirect_target);self.end_headers();return
  if self.server.mode=='oversize':
   self.send_response(200);self.send_header('Content-Length',str(4*1024*1024+1));self.end_headers();return
  if 'tools' in body:
   msg={'role':'assistant','content':None,'tool_calls':[{'id':'fixture-call','type':'function','function':{'name':'read_file','arguments':json.dumps({'path':'input.txt'})}}]}
  else:msg={'role':'assistant','content':body['messages'][-1]['content']}
  response=json.dumps({'choices':[{'message':msg}]}).encode()
  self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(response)));self.end_headers();self.wfile.write(response)

def server():
 s=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 s.mode='tool';s.received=0;s.auth_ok=True
 thread=threading.Thread(target=s.serve_forever,daemon=True);thread.start();return s,thread

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 out=a.output.resolve();out.mkdir(parents=False,exist_ok=False)
 records=[];primary=target=None
 try:
  primary,pt=server();target,tt=server()
  base=f'http://127.0.0.1:{primary.server_port}/v1'
  primary.redirect_target=f'http://127.0.0.1:{target.server_port}/stolen'
  env=dict(os.environ,LOCAL_MODEL_API_KEY=KEY,HTTP_PROXY=f'http://127.0.0.1:{target.server_port}',HTTPS_PROXY=f'http://127.0.0.1:{target.server_port}',http_proxy=f'http://127.0.0.1:{target.server_port}',https_proxy=f'http://127.0.0.1:{target.server_port}',NO_PROXY='',no_proxy='')
  def invoke(url,name):
   return subprocess.run([sys.executable,'-B',str(AGENT),'--base-url',url,'--model','synthetic-model','--case-dir',str(out/name)],env=env,capture_output=True,text=True,timeout=20)
  r=invoke(base,'tool-chain');result=json.loads((out/'tool-chain/result.json').read_text(encoding='utf-8'))
  assert r.returncode==0 and result['passed'] and primary.received==2 and primary.auth_ok
  assert target.received==0,'environment proxy was used'
  assert KEY not in json.dumps(result),'fixture credential was logged'
  records.append({'test':'synthetic-tool-chain-and-no-proxy','passed':True})
  primary.mode='redirect';r=invoke(base,'redirect')
  result=json.loads((out/'redirect/result.json').read_text(encoding='utf-8'))
  assert r.returncode!=0 and not result['passed'] and target.received==0
  assert 'Redirect disabled' in result['error'] and KEY not in json.dumps(result)
  records.append({'test':'redirect-never-forwarded','passed':True})
  primary.mode='oversize';r=invoke(base,'oversize')
  result=json.loads((out/'oversize/result.json').read_text(encoding='utf-8'))
  assert r.returncode!=0 and '4 MiB' in result['error']
  records.append({'test':'response-size-bound','passed':True})
  invalid=[base+'?x=1',base+'#fragment',base.replace('/v1','/other'),base.replace('127.0.0.1','user@127.0.0.1'),base.replace('127.0.0.1','@127.0.0.1'),'http://localhost:70000/v1','http://localhost:0/v1','http://0.0.0.0:1/v1','http://169.254.169.254/v1','http://[fe80::1]:1/v1','http://8.8.8.8/v1']
  count=primary.received
  for i,url in enumerate(invalid):
   name=f'invalid-{i:02d}';r=invoke(url,name)
   assert r.returncode!=0 and not (out/name).exists()
  assert primary.received==count and target.received==0
  records.append({'test':'invalid-urls-rejected-before-file-or-network','cases':len(invalid),'passed':True})
 finally:
  if primary:primary.shutdown();primary.server_close()
  if target:target.shutdown();target.server_close()
 # Mock the CPU process only. No runtime executable or model inference is run.
 assets=out/'cpu-assets';assets.mkdir();model=assets/'qwen2.5-0.5b-instruct-q4-k-m.gguf';model.write_bytes(b'synthetic-fixture')
 runtime=assets/'llama-b11046';runtime.mkdir();(runtime/'llama-bench').write_text('fixture only',encoding='utf-8')
 spec=importlib.util.spec_from_file_location('cpu_helper_fixture',CPU);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.MODEL_HASH=hashlib.sha256(model.read_bytes()).hexdigest()
 original_read=Path.read_text;seen=[]
 def read_text(path,*args,**kwargs):
  if path.as_posix()=='/proc/meminfo':return 'MemAvailable: 4194304 kB\n'
  return original_read(path,*args,**kwargs)
 def fake_run(cmd,**kwargs):
  seen.append(cmd)
  if cmd[0]=='systemctl':
   assert cmd==['systemctl','--user','show','--property=Version','--value']
   return subprocess.CompletedProcess(cmd,0,stdout=b'fixture-version',stderr=b'')
  raise subprocess.TimeoutExpired(cmd,180)
 capture=io.StringIO()
 with mock.patch.object(sys,'argv',[str(CPU),'--assets',str(assets),'--output',str(out/'cpu-timeout')]),mock.patch.object(module.platform,'system',return_value='Linux'),mock.patch.object(module.platform,'machine',return_value='x86_64'),mock.patch.object(module.platform,'release',return_value='fixture-linux'),mock.patch.object(Path,'read_text',read_text),mock.patch.object(module.shutil,'which',side_effect=lambda name:name),mock.patch.object(module.subprocess,'run',side_effect=fake_run),contextlib.redirect_stdout(capture):
  try:module.main()
  except SystemExit as exc:assert exc.code==124
 record=json.loads((out/'cpu-timeout/invocation.json').read_text(encoding='utf-8'))
 assert record['timed_out'] and record['exit_code']==124 and record['scope_bounded'] and len(seen)==2
 records.append({'test':'cpu-timeout-preserves-invocation-and-bounded-manager-probe','passed':True})
 with (out/'summary.json').open('x',encoding='utf-8') as f:json.dump({'tests':records,'real_models_used':False,'downloads':False},f,indent=2)
 print(json.dumps({'passed':len(records),'invalid_url_cases':len(invalid),'failed':0}))
if __name__=='__main__':main()
