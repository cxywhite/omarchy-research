from pathlib import Path
import difflib, hashlib, http.client, http.server, json, os, subprocess, threading, time
CASE="aider-research-closure-06"
RID="qwen2.5-0.5b-instruct-q4-k-m"
PORT=11447
ROOT=Path.home()/".local/state/omarchy/experiments/agent-closure-2026-12-08"
base=ROOT/CASE; home=base/"home"; work=base/"work"; bindir=base/"bin"
for path in (base,home,work,bindir): path.mkdir(parents=True,exist_ok=False if path==base else True)
source=ROOT/"dsh-omarchy-handoff-07"/"omarchy-agent"
EXPECTED_SOURCE_SHA256="8d379aa8589007cf1cc71fe7204bc842bab7cbc94783d0027bc71237d9210522"
if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED_SOURCE_SHA256: raise RuntimeError("fixed Omarchy source copy missing or changed")
source_text=source.read_text(encoding="utf-8")
needle='case "$agent" in\nopencode)'
branch='''case "$agent" in
aider)
  resume_supported=true
  command=(aider --yes-always)
  if [[ -n $session ]]; then
    command+=(--chat-history-file "$session" --restore-chat-history --edit-format ask)
  elif [[ $continue_last == "true" ]]; then
    command+=(--restore-chat-history)
  fi
  [[ -n ${prompt:-} ]] && command+=(--message "$prompt")
  ;;
opencode)'''
if source_text.count(needle)!=1: raise RuntimeError("research patch anchor changed")
adapted_text=source_text.replace(needle,branch)
launcher=base/"omarchy-agent-research"; launcher.write_text(adapted_text,encoding="utf-8"); launcher.chmod(0o755)
patch=''.join(difflib.unified_diff(source_text.splitlines(True),adapted_text.splitlines(True),fromfile="omarchy-agent",tofile="omarchy-agent-research"))
(base/"research-launcher.patch.txt").write_text(patch,encoding="utf-8")
python=Path("/tmp/omarchy-agent-onboarding-20261202-01/packages/python/bin/python3.12")
site=Path("/tmp/omarchy-agent-onboarding-20261202-01/packages/aider/site-packages")
if not python.is_file() or not (site/"aider").is_dir(): raise RuntimeError("preserved Aider runtime is missing")
fixture=work/"path/to/fixture.txt"; fixture.parent.mkdir(parents=True)
initial=b"TRAILING_NEWLINE_FIXTURE"; expected=initial+b"\n"; fixture.write_bytes(initial)
canary="AIDER_MEMORY_2026_12_08_EDIT_R6"
history=work/".aider.chat.history.md"
existing_key=Path.home()/".local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-01/api-key"
if not existing_key.is_file(): raise RuntimeError("isolated model key fixture is absent")
api_key=existing_key.read_text(encoding="utf-8").strip()
model_metadata=base/"model-metadata.json"
model_metadata.write_text(json.dumps({f"openai/{RID}":{"max_tokens":4096,"max_input_tokens":4096,"max_output_tokens":512,"input_cost_per_token":0,"output_cost_per_token":0,"litellm_provider":"openai","mode":"chat"}},indent=2),encoding="utf-8")
wrapper=bindir/"aider"
wrapper.write_text(f'''#!/bin/bash
export PYTHONPATH={site}
exec {python} -B -m aider \\
  --model openai/{RID} \\
  --model-metadata-file {model_metadata} \\
  --weak-model openai/{RID} \\
  --editor-model openai/{RID} \\
  --openai-api-base http://127.0.0.1:{PORT}/v1 \\
  --edit-format whole \\
  --file {fixture} \\
  --no-git --no-auto-commits --no-analytics --no-check-update \\
  --no-show-release-notes --no-show-model-warnings --no-check-model-accepts-settings \\
  --no-fancy-input --no-pretty --no-stream --map-tokens 0 --timeout 180 \\
  "$@"
''',encoding="utf-8"); wrapper.chmod(0o755)
request_meta=[]; phase={"name":"setup"}
class Proxy(http.server.BaseHTTPRequestHandler):
 protocol_version="HTTP/1.1"
 def log_message(self,*args): pass
 def _handle(self):
  length=int(self.headers.get("Content-Length","0") or 0); body=self.rfile.read(length) if length else b""
  meta={"phase":phase["name"],"method":self.command,"path":self.path,"body_bytes":len(body)}
  try:
   payload=json.loads(body or b"{}")
   serialized=json.dumps(payload,ensure_ascii=False)
   meta.update({"model":payload.get("model"),"client_max_tokens":payload.get("max_tokens"),"message_count":len(payload.get("messages") or []),"contains_canary":canary in serialized})
   if self.path.endswith("/chat/completions"):
    payload["max_tokens"]=128
    body=json.dumps(payload,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    meta["forwarded_max_tokens"]=128
  except Exception as e: meta["parse_error"]=type(e).__name__
  headers={k:v for k,v in self.headers.items() if k.lower() not in ("host","content-length","connection","transfer-encoding")}; headers["Content-Length"]=str(len(body)); headers["Host"]="127.0.0.1:56472"
  conn=http.client.HTTPConnection("192.0.2.36",56472,timeout=300)
  try:
   conn.request(self.command,self.path,body=body,headers=headers); response=conn.getresponse(); data=response.read()
   meta.update({"response_status":response.status,"response_bytes":len(data),"response_body_utf8":data.decode("utf-8",errors="replace")} )
   self.send_response(response.status,response.reason)
   for k,v in response.getheaders():
    if k.lower() not in ("content-length","connection","transfer-encoding"): self.send_header(k,v)
   self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data); self.wfile.flush()
  finally: conn.close(); request_meta.append(meta)
 do_GET=do_POST=do_PUT=do_DELETE=do_PATCH=do_OPTIONS=do_HEAD=_handle
server=http.server.ThreadingHTTPServer(("127.0.0.1",PORT),Proxy); server.daemon_threads=True
threading.Thread(target=server.serve_forever,daemon=True).start()
env={**os.environ,"HOME":str(home),"XDG_CONFIG_HOME":str(home/".config"),"XDG_DATA_HOME":str(home/".local/share"),"XDG_STATE_HOME":str(home/".local/state"),"XDG_CACHE_HOME":str(home/".cache"),"PATH":str(bindir)+os.pathsep+os.environ.get("PATH",""),"AIDER_OPENAI_API_KEY":api_key,"LITELLM_LOCAL_MODEL_COST_MAP":"true","NO_PROXY":"127.0.0.1,localhost,192.0.2.36","no_proxy":"127.0.0.1,localhost,192.0.2.36"}
def run(name,args):
 phase["name"]=name; started=time.monotonic()
 p=subprocess.run(args,env=env,cwd=work,text=True,capture_output=True,timeout=300)
 return {"returncode":p.returncode,"elapsed_seconds":round(time.monotonic()-started,3),"stdout":p.stdout,"stderr":p.stderr}
first_prompt=f"Remember the session canary {canary}. Keep the text in path/to/fixture.txt unchanged and add exactly one trailing newline. Return the complete file in Aider whole-file format."
first=run("first",[str(launcher),"--inline","--agent","aider","--prompt",first_prompt])
first_bytes=fixture.read_bytes() if fixture.is_file() else None
history_after_first=history.read_text(encoding="utf-8") if history.is_file() else ""
second_prompt="What exact session canary did I tell you to remember in the previous turn? Reply with only that canary."
second=run("resume",[str(launcher),"--inline","--agent","aider","--session",str(history),"--prompt",second_prompt])
server.shutdown(); server.server_close()
work_files=sorted(str(p.relative_to(work)) for p in work.rglob("*") if p.is_file())
checks={
 "fixed_source_hash_matches":hashlib.sha256(source.read_bytes()).hexdigest()==EXPECTED_SOURCE_SHA256,
 "research_branch_added":'aider)' in patch and '--restore-chat-history' in patch,
 "aider_version_0862":"0.86.2" in subprocess.run([str(python),"-B","-m","aider","--version"],env={**env,"PYTHONPATH":str(site)},text=True,capture_output=True,timeout=30).stdout,
 "first_returncode_zero":first["returncode"]==0,
 "first_real_model_200":any(x.get("phase")=="first" and x.get("response_status")==200 for x in request_meta),
 "fixture_exactly_edited":first_bytes==expected and hashlib.sha256(initial).hexdigest()!=hashlib.sha256(first_bytes).hexdigest(),
 "history_created":history.is_file() and canary in history_after_first,
 "resume_returncode_zero":second["returncode"]==0,
 "resume_request_contains_canary":any(x.get("phase")=="resume" and x.get("contains_canary") and x.get("response_status")==200 for x in request_meta),
 "resume_response_contains_canary":canary in second["stdout"],
 "source_copy_unchanged":hashlib.sha256(source.read_bytes()).hexdigest()==EXPECTED_SOURCE_SHA256,
}
checks["all_checks_pass"]=all(checks.values())
record={"case":CASE,"classification":"research-adapter-for-unlisted-agent","source":{"path":str(source),"sha256":EXPECTED_SOURCE_SHA256},"adapter":{"path":str(launcher),"sha256":hashlib.sha256(launcher.read_bytes()).hexdigest(),"patch_lines":len(patch.splitlines())},"aider_version":"0.86.2","model":RID,"edit_task":{"relative_path":"path/to/fixture.txt","instruction":"add one trailing newline to the one-line isolated fixture","initial_bytes":len(initial),"initial_sha256":hashlib.sha256(initial).hexdigest(),"expected_bytes":len(expected),"expected_sha256":hashlib.sha256(expected).hexdigest(),"final_bytes":len(first_bytes) if first_bytes is not None else None,"final_sha256":hashlib.sha256(first_bytes).hexdigest() if first_bytes is not None else None},"first":{"returncode":first["returncode"],"elapsed_seconds":first["elapsed_seconds"],"stdout":first["stdout"],"stderr":first["stderr"]},"resume":{"returncode":second["returncode"],"elapsed_seconds":second["elapsed_seconds"],"stdout":second["stdout"],"stderr":second["stderr"]},"history":{"path":str(history),"bytes":history.stat().st_size if history.is_file() else 0,"contains_canary":canary in history_after_first},"request_metadata":request_meta,"work_files":work_files,"checks":checks}
text=json.dumps(record,ensure_ascii=False,indent=2); (base/"result.json").write_text(text,encoding="utf-8")
for name,data in (("result.json",text),("research-launcher.patch.txt",patch),("first.stdout",first["stdout"]),("first.stderr",first["stderr"]),("resume.stdout",second["stdout"]),("resume.stderr",second["stderr"])): upload_file(CASE,name,data)
print(text)
if not checks["all_checks_pass"]: raise RuntimeError("Aider research closure failed")
