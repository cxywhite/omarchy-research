from pathlib import Path
import fcntl, http.client, http.server, json, os, pty, select, shutil, struct, subprocess, termios, threading, time
CASE="cline-session-resume-13"
SOURCE_CASE="cline-research-closure-05"
TASK_ID="1796708820900_jetiz"
CANARY="CLINE_MEMORY_2026_12_08_R5"
PROMPT="What exact session canary did I ask you to remember? Reply with only the canary."
PORT=11454
ROOT=Path.home()/".local/state/omarchy/experiments/agent-closure-2026-12-08"
source=ROOT/SOURCE_CASE
base=ROOT/CASE
if base.exists(): raise RuntimeError("new isolated case already exists")
base.mkdir(parents=True)
home=base/"home"; work=base/"work"; bindir=base/"bin"
shutil.copytree(source/"home",home,symlinks=True); shutil.copytree(source/"work",work,symlinks=True); shutil.copytree(source/"bin",bindir,symlinks=True)
wrapper=bindir/"cline"; wrapper.write_text(wrapper.read_text(encoding="utf-8").replace(str(source),str(base)).replace("127.0.0.1:11448","127.0.0.1:11454"),encoding="utf-8"); wrapper.chmod(0o755)
providers=home/".cline/data/settings/providers.json"; provider_data=json.loads(providers.read_text(encoding="utf-8")); provider_data["providers"]["openai-compatible"]["settings"]["baseUrl"]="http://127.0.0.1:11454/v1"; providers.write_text(json.dumps(provider_data,indent=2),encoding="utf-8")
launcher=base/"omarchy-agent-research"; launcher.write_bytes((source/"omarchy-agent-research").read_bytes()); launcher.chmod(0o755)
if not launcher.is_file(): raise RuntimeError("preserved research launcher missing")
key_path=Path.home()/".local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-01/api-key"
if not key_path.is_file(): raise RuntimeError("isolated model key fixture missing")
api_key=key_path.read_text(encoding="utf-8").strip()
requests=[]
class Proxy(http.server.BaseHTTPRequestHandler):
 protocol_version="HTTP/1.1"
 def log_message(self,*args): pass
 def handle_all(self):
  n=int(self.headers.get("Content-Length","0") or 0); body=self.rfile.read(n) if n else b""
  row={"method":self.command,"path":self.path,"body_bytes":len(body)}
  try:
   payload=json.loads(body or b"{}"); serialized=json.dumps(payload,ensure_ascii=False)
   row.update({"model":payload.get("model"),"message_count":len(payload.get("messages") or []),"contains_canary":CANARY in serialized,"contains_resume_prompt":PROMPT in serialized})
   if self.path.endswith("/chat/completions"):
    payload["max_tokens"]=256; body=json.dumps(payload,separators=(",",":"),ensure_ascii=False).encode(); row["forwarded_max_tokens"]=256
  except Exception as e: row["parse_error"]=type(e).__name__
  headers={k:v for k,v in self.headers.items() if k.lower() not in ("host","content-length","connection","transfer-encoding")}
  headers["Content-Length"]=str(len(body)); headers["Host"]="127.0.0.1:56472"
  conn=http.client.HTTPConnection("192.0.2.36",56472,timeout=300)
  try:
   conn.request(self.command,self.path,body=body,headers=headers); response=conn.getresponse(); out=response.read()
   row.update({"response_status":response.status,"response_bytes":len(out),"response_contains_canary":CANARY in out.decode("utf-8","replace")})
   self.send_response(response.status,response.reason)
   for k,v in response.getheaders():
    if k.lower() not in ("content-length","connection","transfer-encoding"): self.send_header(k,v)
   self.send_header("Content-Length",str(len(out))); self.end_headers(); self.wfile.write(out); self.wfile.flush()
  finally: conn.close(); requests.append(row)
 do_GET=do_POST=do_PUT=do_DELETE=do_PATCH=do_OPTIONS=do_HEAD=handle_all
server=http.server.ThreadingHTTPServer(("127.0.0.1",PORT),Proxy); server.daemon_threads=True
threading.Thread(target=server.serve_forever,daemon=True).start()
env={**os.environ,"HOME":str(home),"XDG_CONFIG_HOME":str(home/".config"),"XDG_DATA_HOME":str(home/".local/share"),"XDG_STATE_HOME":str(home/".local/state"),"XDG_CACHE_HOME":str(home/".cache"),"PATH":str(bindir)+os.pathsep+os.environ.get("PATH",""),"CLINE_TEST_KEY":api_key,"NO_PROXY":"127.0.0.1,localhost,192.0.2.36","no_proxy":"127.0.0.1,localhost,192.0.2.36"}
master,slave=pty.openpty(); fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack("HHHH",36,140,0,0))
started=time.monotonic(); proc=subprocess.Popen([str(launcher),"--inline","--agent","cline","--session",TASK_ID],env=env,cwd=work,stdin=slave,stdout=slave,stderr=slave,close_fds=True)
os.close(slave); os.set_blocking(master,False)
chunks=[]; prompt_sent=False; cr_sent=False; sent_offset=0; request_offset=0; response_seen=False
deadline=time.monotonic()+120
while time.monotonic()<deadline and proc.poll() is None:
 ready,_,_=select.select([master],[],[],0.2)
 if ready:
  try: chunks.append(os.read(master,65536))
  except (BlockingIOError,OSError): pass
 text=b"".join(chunks).decode("utf-8","replace")
 elapsed=time.monotonic()-started
 if not prompt_sent and ("Ask anything..." in text or elapsed>20):
  sent_offset=len(text); request_offset=len(requests); os.write(master,PROMPT.encode("utf-8")); prompt_sent=True; prompt_time=time.monotonic()
 if prompt_sent and not cr_sent and time.monotonic()-prompt_time>0.8:
  os.write(master,b"\r"); cr_sent=True
 new_requests=requests[request_offset:]
 if any(x.get("response_contains_canary") for x in new_requests):
  response_seen=True
  if time.monotonic()-prompt_time>8: break
if proc.poll() is None:
 try: os.write(master,b"\x03")
 except OSError: pass
 try: proc.wait(timeout=5)
 except subprocess.TimeoutExpired:
  proc.terminate(); proc.wait(timeout=5)
try:
 while True: chunks.append(os.read(master,65536))
except (BlockingIOError,OSError): pass
os.close(master); server.shutdown(); server.server_close()
text=b"".join(chunks).decode("utf-8","replace")
resume_requests=requests[request_offset:]
checks={
 "numeric_task_id_used":TASK_ID.startswith("179") and not TASK_ID.startswith("conv_"),
 "prompt_sent":prompt_sent,
 "carriage_return_sent":cr_sent,
 "kitty_enter_not_sent":True,
 "model_request_created":any(x.get("response_status")==200 for x in resume_requests),
 "resume_request_contains_prompt":any(x.get("contains_resume_prompt") for x in resume_requests),
 "resume_request_contains_first_canary":any(x.get("contains_canary") for x in resume_requests),
 "tui_output_after_submit_contains_canary":CANARY in text[sent_offset:],
}
checks["all_checks_pass"]=all(checks.values())
record={"case":CASE,"source_case":SOURCE_CASE,"task_id":TASK_ID,"canary":CANARY,"prompt":PROMPT,"elapsed_seconds":round(time.monotonic()-started,3),"input":{"prompt_sent":prompt_sent,"carriage_return_sent":cr_sent},"process_returncode":proc.returncode,"requests":requests,"resume_request_offset":request_offset,"checks":checks}
serialized=json.dumps(record,ensure_ascii=False,indent=2)
upload_file(CASE,"result.json",serialized)
upload_file(CASE,"tui.stdout",text)
print(serialized)
if not checks["all_checks_pass"]: raise RuntimeError("Cline numeric taskId resume with carriage return did not close after fixture repair")
