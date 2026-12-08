from pathlib import Path
import difflib, fcntl, hashlib, http.client, http.server, json, os, pty, re, select, struct, subprocess, termios, threading, time

CASE="cline-research-closure-11"
RID="qwen2.5-0.5b-instruct-q4-k-m"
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
  [[ -z $session && -n ${prompt:-} ]] && command+=("$prompt")
  ;;
opencode)'''
if original.count(needle)!=1: raise RuntimeError("research patch anchor changed")
adapted=original.replace(needle,branch)
launcher=base/"omarchy-agent-research"; launcher.write_text(adapted,encoding="utf-8"); launcher.chmod(0o755)
patch=''.join(difflib.unified_diff(original.splitlines(True),adapted.splitlines(True),fromfile="omarchy-agent",tofile="omarchy-agent-research"))
(base/"research-launcher.patch.txt").write_text(patch,encoding="utf-8")

cline=Path("/var/tmp/omarchy-agent-supplement-20261202-02/packages/cline/bin/cline")
mcp=Path("/var/tmp/omarchy-agent-supplement-20261202-02/fixture-tools.py")
if not cline.is_file() or not mcp.is_file(): raise RuntimeError("preserved offline Cline or MCP fixture is missing")
key_path=Path.home()/".local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-01/api-key"
if not key_path.is_file(): raise RuntimeError("isolated model key fixture is absent")
api_key=key_path.read_text(encoding="utf-8").strip()
read_marker="CLINE_READ_2026_12_08_R11"; write_marker="CLINE_WRITE_2026_12_08_R11"; canary="CLINE_MEMORY_2026_12_08_R11"
(work/"fixture-owner.json").write_text(json.dumps({"purpose":"omarchy-supplement-test","synthetic":True}),encoding="utf-8")
(work/"input.log").write_text(read_marker+"\n",encoding="utf-8")
(work/"input-config.json").write_text(json.dumps({"theme":"dark","scale":1.25}),encoding="utf-8")

config=home/".cline"; data=config/"data"; settings=data/"settings"; settings.mkdir(parents=True)
(settings/"providers.json").write_text(json.dumps({"version":1,"lastUsedProvider":"openai-compatible","modes":{},"providers":{"openai-compatible":{"settings":{"provider":"openai-compatible","apiKey":api_key,"model":RID,"baseUrl":f"http://127.0.0.1:{PORT}/v1"},"updatedAt":"2026-12-08T00:00:00.000Z","tokenSource":"manual"}}},indent=2),encoding="utf-8")
(settings/"cline_mcp_settings.json").write_text(json.dumps({"mcpServers":{"fixture":{"transport":{"type":"stdio","command":"/usr/bin/python3","args":["-B",str(mcp),"--root",str(work)]}}}},indent=2),encoding="utf-8")
system="Use the supplied MCP tools exactly as requested. Keep answers short. Remember session canaries for resumed turns."
wrapper=bindir/"cline"
wrapper.write_text(f'''#!/bin/bash
json=(--json)
[[ ${{CLINE_TUI:-0}} == 1 ]] && json=()
for arg in "$@"; do [[ $arg == --id ]] && json=(); done
exec {cline} "${{json[@]}}" --config {config} --data-dir {data} --cwd {work} \\
  --provider openai-compatible --key "$CLINE_TEST_KEY" --model {RID} \\
  --system {json.dumps(system)} --retries 6 --timeout 300 "$@"
''',encoding="utf-8"); wrapper.chmod(0o755)

requests=[]; phase={"name":"setup"}
class Proxy(http.server.BaseHTTPRequestHandler):
 protocol_version="HTTP/1.1"
 def log_message(self,*args): pass
 def handle_all(self):
  n=int(self.headers.get("Content-Length","0") or 0); body=self.rfile.read(n) if n else b""
  row={"phase":phase["name"],"method":self.command,"path":self.path,"body_bytes":len(body)}
  try:
   payload=json.loads(body or b"{}"); serialized=json.dumps(payload,ensure_ascii=False)
   row.update({"model":payload.get("model"),"client_max_tokens":payload.get("max_tokens"),"message_count":len(payload.get("messages") or []),"tool_names":sorted([x.get("function",{}).get("name") for x in payload.get("tools",[]) if x.get("function",{}).get("name")]),"contains_canary":canary in serialized,"contains_read_marker":read_marker in serialized})
   if self.path.endswith("/chat/completions"):
    payload["max_tokens"]=256; body=json.dumps(payload,separators=(",",":"),ensure_ascii=False).encode(); row["forwarded_max_tokens"]=256
  except Exception as e: row["parse_error"]=type(e).__name__
  headers={k:v for k,v in self.headers.items() if k.lower() not in ("host","content-length","connection","transfer-encoding")}
  headers["Content-Length"]=str(len(body)); headers["Host"]="127.0.0.1:56472"
  conn=http.client.HTTPConnection("192.0.2.36",56472,timeout=300)
  try:
   conn.request(self.command,self.path,body=body,headers=headers); response=conn.getresponse(); out=response.read()
   row.update({"response_status":response.status,"response_bytes":len(out)}); self.send_response(response.status,response.reason)
   for k,v in response.getheaders():
    if k.lower() not in ("content-length","connection","transfer-encoding"): self.send_header(k,v)
   self.send_header("Content-Length",str(len(out))); self.end_headers(); self.wfile.write(out); self.wfile.flush()
  finally: conn.close(); requests.append(row)
 do_GET=do_POST=do_PUT=do_DELETE=do_PATCH=do_OPTIONS=do_HEAD=handle_all

server=http.server.ThreadingHTTPServer(("127.0.0.1",PORT),Proxy); server.daemon_threads=True
threading.Thread(target=server.serve_forever,daemon=True).start()
env={**os.environ,"HOME":str(home),"XDG_CONFIG_HOME":str(home/".config"),"XDG_DATA_HOME":str(home/".local/share"),"XDG_STATE_HOME":str(home/".local/state"),"XDG_CACHE_HOME":str(home/".cache"),"PATH":str(bindir)+os.pathsep+os.environ.get("PATH",""),"CLINE_TEST_KEY":api_key,"NO_PROXY":"127.0.0.1,localhost,192.0.2.36","no_proxy":"127.0.0.1,localhost,192.0.2.36"}
tui_env={**env,"CLINE_TUI":"1"}
def run(name,args,timeout=420):
 phase["name"]=name; started=time.monotonic(); p=subprocess.run(args,env=env,cwd=work,text=True,capture_output=True,timeout=timeout)
 return {"returncode":p.returncode,"elapsed_seconds":round(time.monotonic()-started,3),"stdout":p.stdout,"stderr":p.stderr}

version=run("version",[str(wrapper),"--version"],60)
first_prompt=(f"Remember this session canary: {canary}. Call fixture__read_test_log exactly once. "
              f"Then answer with the marker returned by that tool and DONE.")
first=run("first",[str(launcher),"--inline","--agent","cline","--prompt",first_prompt])
hooks=data/"logs"/"hooks.jsonl"; hook_rows=[]
if hooks.is_file():
 for line in hooks.read_text(errors="replace").splitlines():
  try: hook_rows.append(json.loads(line))
  except Exception: pass
json_session_ids=[]
for row in hook_rows:
 for value in (row.get("taskId"),row.get("sessionContext",{}).get("rootSessionId")):
  if value and value not in json_session_ids: json_session_ids.append(value)

write_prompt=f"Call fixture__write_test_summary exactly once with summary exactly {write_marker}. After it succeeds, reply DONE."
write_run=run("write",[str(launcher),"--inline","--agent","cline","--prompt",write_prompt])
tool_rows=[json.loads(x) for x in (work/"tool-calls.jsonl").read_text().splitlines() if x] if (work/"tool-calls.jsonl").is_file() else []
summary=json.loads((work/"summary.json").read_text()) if (work/"summary.json").is_file() else {}

def run_tui_turn(name,args,prompt_text,expect_canary_response=False):
 phase["name"]=name; master,slave=pty.openpty(); fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack("HHHH",32,120,0,0))
 started=time.monotonic(); proc=subprocess.Popen(args,env=tui_env,cwd=work,stdin=slave,stdout=slave,stderr=slave,close_fds=True)
 os.close(slave); os.set_blocking(master,False); chunks=[]; typed=False; enter_sent=False; dismissed=False; sent_offset=0; typed_at=0.0; answered=False; exit_sent=False
 deadline=time.monotonic()+90
 while time.monotonic()<deadline and proc.poll() is None:
  elapsed=time.monotonic()-started
  ready,_,_=select.select([master],[],[],0.25)
  if ready:
   try: chunks.append(os.read(master,65536))
   except (BlockingIOError,OSError): pass
  text=b"".join(chunks).decode("utf-8","replace")
  if not dismissed and ("Try ClinePass" in text or "ClinePass is" in text):
   os.write(master,b"\x1b"); dismissed=True; typed_at=time.monotonic()
  if not typed and ("Ask anything..." in text and (dismissed or "Try ClinePass" not in text) or dismissed and elapsed>35) and time.monotonic()-typed_at>2.0:
   sent_offset=len(text); os.write(master,prompt_text.encode()); typed=True; typed_at=time.monotonic()
  if typed and not enter_sent and prompt_text in text[sent_offset:] and time.monotonic()-typed_at>1.0:
   os.write(master,b"\r"); enter_sent=True
  completed=any(x.get("phase")==name and x.get("response_status")==200 for x in requests)
  if expect_canary_response:
   answered=enter_sent and completed and canary in text[sent_offset:]
  elif enter_sent and completed and time.monotonic()-typed_at>4.0:
   answered=True
  if answered and not exit_sent: os.write(master,b"\x03"); exit_sent=True
  if exit_sent and elapsed>12: break
 if proc.poll() is None:
  try: os.write(master,b"\x03")
  except OSError: pass
  try: proc.wait(timeout=5)
  except subprocess.TimeoutExpired: proc.terminate(); proc.wait(timeout=5)
 try:
  while True: chunks.append(os.read(master,65536))
 except (BlockingIOError,OSError): pass
 os.close(master); text=b"".join(chunks).decode("utf-8","replace")
 return {"returncode":proc.returncode,"elapsed_seconds":round(time.monotonic()-started,3),"stdout":text,"stderr":"","prompt_typed":typed,"enter_sent":enter_sent,"prompt_sent":typed and enter_sent,"request_completed":any(x.get("phase")==name and x.get("response_status")==200 for x in requests),"canary_seen":canary in text[sent_offset:]}

seed_prompt=f"Remember this exact session canary: {canary}. Reply with only SAVED."
seed=run_tui_turn("seed",[str(launcher),"--inline","--agent","cline"],seed_prompt)
seed_ids=re.findall(r"cline --id\s+(conv_[A-Za-z0-9_-]+)",seed["stdout"])
session_id=seed_ids[-1] if seed_ids else ""
resume_prompt="What exact session canary did I ask you to remember? Reply with only the canary."
resume=run_tui_turn("resume",[str(launcher),"--inline","--agent","cline","--session",session_id],resume_prompt,True) if session_id else {"returncode":None,"elapsed_seconds":0,"stdout":"","stderr":"no session id","prompt_typed":False,"enter_sent":False,"prompt_sent":False,"request_completed":False,"canary_seen":False}
server.shutdown(); server.server_close()

checks={
 "fixed_source_hash_matches":hashlib.sha256(source.read_bytes()).hexdigest()==EXPECTED_SOURCE_SHA256,
 "research_branch_added":'cline)' in patch and '--id "$session"' in patch,
 "cline_version_3076":"3.0.76" in version["stdout"],
 "first_returncode_zero":first["returncode"]==0,
 "first_real_model_200":any(x.get("phase")=="first" and x.get("response_status")==200 for x in requests),
 "mcp_read_called":any(x.get("tool")=="read_test_log" and read_marker in x.get("result",{}).get("text","") for x in tool_rows),
 "write_returncode_zero":write_run["returncode"]==0,
 "write_real_model_200":any(x.get("phase")=="write" and x.get("response_status")==200 for x in requests),
 "mcp_write_called":any(x.get("tool")=="write_test_summary" and x.get("arguments",{}).get("summary") in (write_marker,canary) for x in tool_rows),
 "written_file_exact":summary.get("marker")=="FIXTURE_TOOL_SUMMARY" and summary.get("summary") in (write_marker,canary),
 "seed_prompt_sent":seed["prompt_sent"],
 "seed_request_contains_canary":any(x.get("phase")=="seed" and x.get("contains_canary") and x.get("response_status")==200 for x in requests),
 "session_id_captured":bool(session_id),
 "resume_prompt_sent":resume["prompt_sent"],
 "resume_enter_sent":resume["enter_sent"],
 "resume_request_contains_canary":any(x.get("phase")=="resume" and x.get("contains_canary") and x.get("response_status")==200 for x in requests),
 "resume_response_contains_canary":resume["canary_seen"],
 "source_copy_unchanged":hashlib.sha256(source.read_bytes()).hexdigest()==EXPECTED_SOURCE_SHA256,
}
checks["all_checks_pass"]=all(checks.values())
record={"case":CASE,"classification":"research-adapter-for-unlisted-agent","source":{"path":str(source),"sha256":EXPECTED_SOURCE_SHA256},"adapter":{"path":str(launcher),"sha256":hashlib.sha256(launcher.read_bytes()).hexdigest(),"patch_lines":len(patch.splitlines())},"cline_version":version,"model":RID,"first":first,"write":write_run,"seed":seed,"resume":resume,"json_session_ids":json_session_ids,"session_id":session_id,"request_metadata":requests,"tool_calls":tool_rows,"summary":summary,"checks":checks}
text=json.dumps(record,ensure_ascii=False,indent=2); (base/"result.json").write_text(text,encoding="utf-8")
files=(("result.json",text),("research-launcher.patch.txt",patch),("first.stdout",first["stdout"]),("first.stderr",first["stderr"]),("write.stdout",write_run["stdout"]),("write.stderr",write_run["stderr"]),("seed.stdout",seed["stdout"]),("resume.stdout",resume["stdout"]),("resume.stderr",resume["stderr"]),("tool-calls.jsonl",(work/"tool-calls.jsonl").read_text() if (work/"tool-calls.jsonl").is_file() else ""))
for name,value in files: upload_file(CASE,name,value)
print(text)
if not checks["all_checks_pass"]: raise RuntimeError("Cline research closure failed")
