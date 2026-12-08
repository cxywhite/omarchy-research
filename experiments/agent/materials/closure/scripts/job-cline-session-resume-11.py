from pathlib import Path
import difflib, hashlib, http.client, http.server, json, os, secrets, subprocess, threading, time
CASE="cline-session-resume-11"
MODEL="qwen2.5-0.5b-instruct-q4-k-m"
PORT=11453
ROOT=Path.home()/".local/state/omarchy/experiments/agent-closure-2026-12-08"
base=ROOT/CASE; home=base/"home"; work=base/"work"; bindir=base/"bin"
for path in (base,home,work,bindir): path.mkdir(parents=True,exist_ok=False if path==base else True)
source=ROOT/"dsh-omarchy-handoff-07"/"omarchy-agent"
EXPECTED_SOURCE_SHA256="8d379aa8589007cf1cc71fe7204bc842bab7cbc94783d0027bc71237d9210522"
if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED_SOURCE_SHA256: raise RuntimeError("fixed source missing or changed")
original=source.read_text(encoding="utf-8")
needle='case "$agent" in\nopencode)'
branch='''case "$agent" in
cline)
  resume_supported=true
  command=(cline --yolo)
  [[ -n $session ]] && command+=(--id "$session")
  [[ -n ${prompt:-} ]] && command+=("$prompt")
  ;;
opencode)'''
if original.count(needle)!=1: raise RuntimeError("research patch anchor changed")
adapted=original.replace(needle,branch)
launcher=base/"omarchy-agent-research"; launcher.write_text(adapted,encoding="utf-8"); launcher.chmod(0o755)
patch=''.join(difflib.unified_diff(original.splitlines(True),adapted.splitlines(True),fromfile="omarchy-agent",tofile="omarchy-agent-research"))
(base/"research-launcher.patch.txt").write_text(patch,encoding="utf-8")
cline=Path("/var/tmp/omarchy-agent-supplement-20261202-02/packages/cline/bin/cline")
if not cline.is_file(): raise RuntimeError("offline Cline missing")
key_path=Path.home()/".local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-01/api-key"
if not key_path.is_file(): raise RuntimeError("isolated model key fixture missing")
api_key=key_path.read_text(encoding="utf-8").strip()
config=home/".cline"; data=config/"data"; settings=data/"settings"; settings.mkdir(parents=True)
(settings/"providers.json").write_text(json.dumps({"version":1,"lastUsedProvider":"openai-compatible","modes":{},"providers":{"openai-compatible":{"settings":{"provider":"openai-compatible","apiKey":api_key,"model":MODEL,"baseUrl":f"http://127.0.0.1:{PORT}/v1"},"updatedAt":"2026-12-08T00:00:00.000Z","tokenSource":"manual"}}},indent=2),encoding="utf-8")
system="Follow the user's instructions. Use no tools except submit_and_exit. When instructed, call submit_and_exit exactly once with the requested summary and verified true."
wrapper=bindir/"cline"
wrapper.write_text(f'''#!/bin/bash
exec {cline} --json --config {config} --data-dir {data} --cwd {work} \\
  --provider openai-compatible --key "$CLINE_TEST_KEY" --model {MODEL} \\
  --system {json.dumps(system)} --retries 6 --timeout 300 "$@"
''',encoding="utf-8"); wrapper.chmod(0o755)
fragment=secrets.token_hex(4).upper(); canary=f"CLINE_MEMORY_{fragment}"
first_prompt=f"Remember this unique token for this session: {canary}. Call submit_and_exit exactly once with summary READY and verified true."
resume_prompt="Repeat the unique token from the earlier user message that begins with CLINE_MEMORY_. Reply with that token only by calling submit_and_exit exactly once with summary set to the token and verified true."
requests=[]; phase={"name":"setup"}
class Proxy(http.server.BaseHTTPRequestHandler):
 protocol_version="HTTP/1.1"
 def log_message(self,*args): pass
 def handle_all(self):
  n=int(self.headers.get("Content-Length","0") or 0); body=self.rfile.read(n) if n else b""
  row={"phase":phase["name"],"method":self.command,"path":self.path,"body_bytes":len(body)}
  try:
   payload=json.loads(body or b"{}"); serialized=json.dumps(payload,ensure_ascii=False)
   row.update({"model":payload.get("model"),"message_count":len(payload.get("messages") or []),"contains_canary":canary in serialized,"contains_first_prompt":first_prompt in serialized,"contains_resume_prompt":resume_prompt in serialized,"tool_names":sorted([x.get("function",{}).get("name") for x in payload.get("tools",[]) if x.get("function",{}).get("name")])})
   if self.path.endswith("/chat/completions"):
    payload["max_tokens"]=256; body=json.dumps(payload,separators=(",",":"),ensure_ascii=False).encode(); row["forwarded_max_tokens"]=256
  except Exception as e: row["parse_error"]=type(e).__name__
  headers={k:v for k,v in self.headers.items() if k.lower() not in ("host","content-length","connection","transfer-encoding")}; headers["Content-Length"]=str(len(body)); headers["Host"]="127.0.0.1:56472"
  conn=http.client.HTTPConnection("192.0.2.36",56472,timeout=300)
  try:
   conn.request(self.command,self.path,body=body,headers=headers); response=conn.getresponse(); out=response.read()
   row.update({"response_status":response.status,"response_bytes":len(out),"response_contains_canary":canary in out.decode("utf-8","replace")})
   self.send_response(response.status,response.reason)
   for k,v in response.getheaders():
    if k.lower() not in ("content-length","connection","transfer-encoding"): self.send_header(k,v)
   self.send_header("Content-Length",str(len(out))); self.end_headers(); self.wfile.write(out); self.wfile.flush()
  finally: conn.close(); requests.append(row)
 do_GET=do_POST=do_PUT=do_DELETE=do_PATCH=do_OPTIONS=do_HEAD=handle_all
server=http.server.ThreadingHTTPServer(("127.0.0.1",PORT),Proxy); server.daemon_threads=True
threading.Thread(target=server.serve_forever,daemon=True).start()
env={**os.environ,"HOME":str(home),"XDG_CONFIG_HOME":str(home/".config"),"XDG_DATA_HOME":str(home/".local/share"),"XDG_STATE_HOME":str(home/".local/state"),"XDG_CACHE_HOME":str(home/".cache"),"PATH":str(bindir)+os.pathsep+os.environ.get("PATH",""),"CLINE_TEST_KEY":api_key,"NO_PROXY":"127.0.0.1,localhost,192.0.2.36","no_proxy":"127.0.0.1,localhost,192.0.2.36"}
def run(name,args,timeout=420):
 phase["name"]=name; started=time.monotonic(); p=subprocess.run(args,env=env,cwd=work,text=True,capture_output=True,timeout=timeout)
 return {"returncode":p.returncode,"elapsed_seconds":round(time.monotonic()-started,3),"stdout":p.stdout,"stderr":p.stderr}
first=run("first",[str(launcher),"--inline","--agent","cline","--prompt",first_prompt])
hooks=data/"logs"/"hooks.jsonl"; hook_rows=[]
if hooks.is_file():
 for line in hooks.read_text(errors="replace").splitlines():
  try: hook_rows.append(json.loads(line))
  except Exception: pass
ids=[]
for row in hook_rows:
 value=str(row.get("taskId") or "")
 if value and value not in ids: ids.append(value)
task_id=next((x for x in ids if x[:1].isdigit()),"")
resume=run("resume",[str(launcher),"--inline","--agent","cline","--session",task_id,"--prompt",resume_prompt]) if task_id else {"returncode":None,"elapsed_seconds":0,"stdout":"","stderr":"no numeric taskId"}
server.shutdown(); server.server_close()
first_requests=[x for x in requests if x.get("phase")=="first"]
resume_requests=[x for x in requests if x.get("phase")=="resume"]
checks={
 "fixed_source_hash_matches":hashlib.sha256(source.read_bytes()).hexdigest()==EXPECTED_SOURCE_SHA256,
 "adapter_maps_session_to_cline_id":'command+=(--id "$session")' in adapted,
 "adapter_preserves_prompt_during_resume":'[[ -n ${prompt:-} ]] && command+=("$prompt")' in adapted,
 "first_returncode_zero":first["returncode"]==0,
 "first_real_model_request":any(x.get("response_status")==200 and x.get("contains_first_prompt") for x in first_requests),
 "first_completed_with_submit_tool":'Submission recorded (verified): READY' in first["stdout"],
 "numeric_task_id_captured":bool(task_id) and task_id[:1].isdigit() and not task_id.startswith("conv_"),
 "resume_returncode_zero":resume["returncode"]==0,
 "resume_real_model_request":any(x.get("response_status")==200 for x in resume_requests),
 "resume_request_contains_new_prompt":any(x.get("contains_resume_prompt") for x in resume_requests),
 "resume_request_contains_first_canary":any(x.get("contains_canary") for x in resume_requests),
 "resume_model_response_contains_canary":any(x.get("response_contains_canary") for x in resume_requests),
 "resume_cli_output_contains_canary":canary in resume["stdout"],
 "resume_completed_with_canary":f"Submission recorded (verified): {canary}" in resume["stdout"],
 "source_copy_unchanged":hashlib.sha256(source.read_bytes()).hexdigest()==EXPECTED_SOURCE_SHA256,
}
checks["all_checks_pass"]=all(checks.values())
record={"case":CASE,"classification":"research-adapter-for-unlisted-agent","model":MODEL,"canary":canary,"first_prompt":first_prompt,"resume_prompt":resume_prompt,"task_ids":ids,"selected_task_id":task_id,"first":first,"resume":resume,"request_metadata":requests,"adapter":{"path":str(launcher),"sha256":hashlib.sha256(launcher.read_bytes()).hexdigest(),"patch_lines":len(patch.splitlines())},"checks":checks}
serialized=json.dumps(record,ensure_ascii=False,indent=2)
for name,value in (("result.json",serialized),("research-launcher.patch.txt",patch),("first.stdout",first["stdout"]),("first.stderr",first["stderr"]),("resume.stdout",resume["stdout"]),("resume.stderr",resume["stderr"])): upload_file(CASE,name,value)
print(serialized)
if not checks["all_checks_pass"]: raise RuntimeError("Cline submit-and-exit session resume did not close")
