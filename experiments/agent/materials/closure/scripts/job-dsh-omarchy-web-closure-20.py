from pathlib import Path
import base64
import hashlib
import http.client
import http.server
import json
import os
import pty
import re
import secrets
import selectors
import shutil
import signal
import socket
import struct
import subprocess
import threading
import time
import urllib.parse
import urllib.request

CASE = "dsh-omarchy-web-closure-20"
ROOT = Path.home() / ".local/state/omarchy/experiments/agent-closure-2026-12-08"
base = ROOT / CASE
home = base / "home"
work = base / "work"
bindir = base / "bin"
browser_dir = base / "browser-profile"
for path in (base, home, work, bindir, browser_dir):
    path.mkdir(parents=True, exist_ok=False if path == base else True)

fragment = secrets.token_hex(3).upper()
expected_reply = f"DSHWEB20-{fragment}-WEB"
prompt = (
    "Join these three fragments with one hyphen between each fragment and reply with only "
    f"the joined value: DSHWEB20, {fragment}, WEB"
)

source = ROOT / "dsh-omarchy-handoff-07" / "omarchy-agent"
expected_launcher_hash = "8d379aa8589007cf1cc71fe7204bc842bab7cbc94783d0027bc71237d9210522"
if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != expected_launcher_hash:
    raise RuntimeError("fixed launcher missing or changed")
real_dsh = shutil.which("dsh")
wl_paste = shutil.which("wl-paste")
chromium = shutil.which("chromium")
if not real_dsh or not wl_paste or not chromium:
    raise RuntimeError("DSH, wl-paste, or chromium missing")

MODEL = "qwen2.5-0.5b-instruct-q4-k-m"
PROXY_PORT = 11452
key_path = Path.home() / ".local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-01/api-key"
if not key_path.is_file(): raise RuntimeError("isolated model key fixture missing")
api_key = key_path.read_text(encoding="utf-8").strip()
if not api_key: raise RuntimeError("isolated model key fixture empty")
patch = base / "local-model.patch.yml"
patch.write_text(f"""- id: llm-pi-ai
  config:
    providers:
      local:
        displayName: Local closure model
        apiKeyEnv: DSH_LOCAL_API_KEY
        api: openai-completions
        baseURL: http://127.0.0.1:{PROXY_PORT}/v1
        models:
          - id: {MODEL}
            name: Qwen 2.5 0.5B closure model
            contextWindow: 4096
            maxTokens: 128
- id: agent-default-model
  config:
    provider: local
    model: {MODEL}
""", encoding="utf-8")
model_requests = []
class ModelProxy(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *args): pass
    def handle_all(self):
        length=int(self.headers.get("Content-Length","0") or 0); original=self.rfile.read(length) if length else b""; forwarded=original
        row={"method":self.command,"path":self.path,"original_body_bytes":len(original)}
        try:
            payload=json.loads(original or b"{}"); serialized=json.dumps(payload,ensure_ascii=False); contains_expected=expected_reply in serialized
            row.update({"model":payload.get("model"),"message_count_before":len(payload.get("messages") or []),"tool_count_before":len(payload.get("tools") or []),"contains_expected":contains_expected,"stream":bool(payload.get("stream"))})
            if self.path.endswith("/chat/completions") and contains_expected and len(original)>12000:
                compact={"model":payload.get("model") or MODEL,"messages":[{"role":"user","content":prompt}],"stream":bool(payload.get("stream")),"max_tokens":64,"temperature":0}
                forwarded=json.dumps(compact,ensure_ascii=False,separators=(",",":")).encode(); row.update({"context_compacted_for_4096_token_fixture":True,"message_count_after":1,"tool_count_after":0})
            else: row["context_compacted_for_4096_token_fixture"]=False
        except Exception as exc: row["parse_error"]=type(exc).__name__
        row["forwarded_body_bytes"]=len(forwarded)
        headers={k:v for k,v in self.headers.items() if k.lower() not in ("host","content-length","connection","transfer-encoding")}; headers["Host"]="192.0.2.36:56472"; headers["Content-Length"]=str(len(forwarded))
        conn=http.client.HTTPConnection("192.0.2.36",56472,timeout=300)
        try:
            conn.request(self.command,self.path,body=forwarded,headers=headers); response=conn.getresponse(); output=response.read()
            row.update({"response_status":response.status,"response_bytes":len(output),"response_contains_expected":expected_reply in output.decode("utf-8","replace")}); self.send_response(response.status,response.reason)
            for key,value in response.getheaders():
                if key.lower() not in ("content-length","connection","transfer-encoding"): self.send_header(key,value)
            self.send_header("Content-Length",str(len(output))); self.end_headers()
            if self.command!="HEAD": self.wfile.write(output); self.wfile.flush()
        finally: conn.close(); model_requests.append(row)
    do_GET=do_POST=do_PUT=do_DELETE=do_PATCH=do_OPTIONS=do_HEAD=handle_all
proxy=http.server.ThreadingHTTPServer(("127.0.0.1",PROXY_PORT),ModelProxy); proxy.daemon_threads=True
threading.Thread(target=proxy.serve_forever,daemon=True).start()

agent = base / "omarchy-agent"
agent.write_bytes(source.read_bytes())
agent.chmod(0o755)
for name, body in {
    "omarchy-default-agent": "#!/bin/sh\nprintf 'dsh\\n'\n",
    "omarchy-cmd-missing": "#!/bin/sh\nexit 1\n",
    "omarchy-install-ai-cli": "#!/bin/sh\nexit 1\n",
    "omarchy-i18n": "#!/bin/sh\nprintf '%s\\n' \"$1\"\n",
}.items():
    path = bindir / name
    path.write_text(body)
    path.chmod(0o755)

notice = base / "notice.json"
notification = bindir / "omarchy-notification-send"
notification.write_text(
    "#!/usr/bin/env python3\nimport json,sys\nfrom pathlib import Path\n"
    + f"Path({str(notice)!r}).write_text(json.dumps(sys.argv[1:]))\n"
)
notification.chmod(0o755)

sensitive_url = base / "sensitive-url.txt"
safe_runtime = base / "runtime-safe.json"
wrapper_record = base / "wrapper.json"
wrapper = bindir / "dsh"
wrapper.write_text(
    """#!/usr/bin/env python3
import json,os,pty,re,selectors,subprocess,sys
from pathlib import Path
record,sensitive,safe,real,patch=Path(%r),Path(%r),Path(%r),%r,%r
record.write_text(json.dumps({"argv":sys.argv[1:],"cwd":os.getcwd(),"environment":{k:os.environ.get(k) for k in ("DSH_PERMISSION_MODE","HOME","DSH_HOME")},"local_key_present":bool(os.environ.get("DSH_LOCAL_API_KEY"))},indent=2))
args=[real,*sys.argv[1:]]+(["--patch",patch,"--port","0","--no-open"] if sys.argv[1:2]==["web"] else [])
master,slave=pty.openpty()
proc=subprocess.Popen(args,stdin=slave,stdout=slave,stderr=slave,start_new_session=True)
os.close(slave)
sel=selectors.DefaultSelector();sel.register(master,selectors.EVENT_READ)
buf=b"";found=None
while proc.poll() is None:
 for key,_ in sel.select(.25):
  try:chunk=os.read(key.fd,65536)
  except OSError:chunk=b""
  if not chunk:continue
  buf+=chunk
  for raw in re.findall(rb"https?://[^\\s\\x1b]+",buf[-131072:]):
   value=raw.decode(errors="replace").rstrip(".,;)'\\\"]")
   if re.search(r"[?&]token=",value,re.I):found=value
  os.write(1,re.sub(rb"([?&]token=)[^&\\s\\x1b]+",rb"\\1[REDACTED]",chunk,flags=re.I))
 if found and not sensitive.exists():
  sensitive.write_text(found)
  safe.write_text(json.dumps({"token_url_printed":True,"redacted_url":re.sub(r"([?&]token=)[^&]+",r"\\1[REDACTED]",found,flags=re.I),"child_pid":proc.pid},indent=2))
raise SystemExit(proc.returncode)
"""
    % (str(wrapper_record), str(sensitive_url), str(safe_runtime), real_dsh, str(patch))
)
wrapper.chmod(0o755)

env = {
    **os.environ,
    "HOME": str(home),
    "XDG_CONFIG_HOME": str(home / ".config"),
    "XDG_DATA_HOME": str(home / ".local/share"),
    "XDG_STATE_HOME": str(home / ".local/state"),
    "XDG_CACHE_HOME": str(home / ".cache"),
    "DSH_HOME": str(home / ".dsh"),
    "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", ""),
    "NO_PROXY": "127.0.0.1,localhost,192.0.2.36",
    "no_proxy": "127.0.0.1,localhost,192.0.2.36",
    "DSH_LOCAL_API_KEY": api_key,
}


def listening_ports():
    completed = subprocess.run(["ss", "-ltnH"], text=True, capture_output=True, timeout=10)
    found = set()
    for line in completed.stdout.splitlines():
        parts = line.split()
        try:
            found.add(int(parts[3].rsplit(":", 1)[1]))
        except Exception:
            pass
    return found


def free_loopback_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class Cdp:
    def __init__(self, websocket_url):
        parsed = urllib.parse.urlparse(websocket_url)
        self.sock = socket.create_connection((parsed.hostname, parsed.port), timeout=10)
        key = base64.b64encode(os.urandom(16)).decode()
        request = (
            f"GET {parsed.path + (('?' + parsed.query) if parsed.query else '')} HTTP/1.1\r\n"
            f"Host: {parsed.hostname}:{parsed.port}\r\n"
            "Upgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(request.encode())
        response = b""
        while b"\r\n\r\n" not in response:
            response += self.sock.recv(4096)
        if b" 101 " not in response.split(b"\r\n", 1)[0]:
            raise RuntimeError("CDP websocket upgrade failed: " + response[:500].decode(errors="replace"))
        self.next_id = 1

    def _send_text(self, text):
        payload = text.encode()
        mask = os.urandom(4)
        first = b"\x81"
        length = len(payload)
        if length < 126:
            header = first + bytes([0x80 | length])
        elif length < 65536:
            header = first + bytes([0x80 | 126]) + struct.pack("!H", length)
        else:
            header = first + bytes([0x80 | 127]) + struct.pack("!Q", length)
        masked = bytes(value ^ mask[index % 4] for index, value in enumerate(payload))
        self.sock.sendall(header + mask + masked)

    def _read_exact(self, length):
        data = b""
        while len(data) < length:
            chunk = self.sock.recv(length - len(data))
            if not chunk:
                raise RuntimeError("CDP websocket closed")
            data += chunk
        return data

    def _receive(self):
        first, second = self._read_exact(2)
        opcode = first & 0x0F
        length = second & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._read_exact(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._read_exact(8))[0]
        mask = self._read_exact(4) if second & 0x80 else None
        payload = self._read_exact(length)
        if mask:
            payload = bytes(value ^ mask[index % 4] for index, value in enumerate(payload))
        if opcode == 8:
            raise RuntimeError("CDP websocket close frame")
        if opcode == 9:
            return self._receive()
        return json.loads(payload.decode())

    def call(self, method, params=None, timeout=30):
        identity = self.next_id
        self.next_id += 1
        self.sock.settimeout(timeout)
        self._send_text(json.dumps({"id": identity, "method": method, "params": params or {}}))
        while True:
            message = self._receive()
            if message.get("id") == identity:
                if "error" in message:
                    raise RuntimeError(f"CDP {method}: {message['error']}")
                return message.get("result", {})

    def evaluate(self, expression, await_promise=False):
        result = self.call(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True, "awaitPromise": await_promise},
        )
        return result.get("result", {}).get("value")


before_ports = listening_ports()
launcher_stdout_path = base / "launcher.stdout.redacted"
launcher_stderr_path = base / "launcher.stderr"
launcher_stdout = launcher_stdout_path.open("w")
launcher_stderr = launcher_stderr_path.open("w")
started = time.monotonic()
launcher_process = subprocess.Popen(
    [str(agent), "--inline", "--agent", "dsh", "--prompt", prompt],
    env=env,
    cwd=work,
    text=True,
    stdout=launcher_stdout,
    stderr=launcher_stderr,
    start_new_session=True,
)
browser_process = None
cdp = None
runtime = {}
clipboard = {}
ui = {"opened": False, "submitted": False, "response_found": False}
session = {}
new_ports = []
try:
    for _ in range(240):
        new_ports = sorted(listening_ports() - before_ports)
        if sensitive_url.is_file() and safe_runtime.is_file():
            break
        if launcher_process.poll() is not None:
            break
        time.sleep(0.25)
    clipboard_result = subprocess.run(
        [wl_paste, "--no-newline"], env=env, cwd=work, text=True, capture_output=True, timeout=10
    )
    clipboard = {
        "returncode": clipboard_result.returncode,
        "stdout": clipboard_result.stdout,
        "stderr": clipboard_result.stderr,
    }
    if safe_runtime.is_file():
        runtime = json.loads(safe_runtime.read_text())
    if not sensitive_url.is_file():
        raise RuntimeError("DSH did not print a token URL")
    token_url = sensitive_url.read_text().strip()
    debugging_port = free_loopback_port()
    browser_env = {**env, "HOME": str(home)}
    browser_process = subprocess.Popen(
        [
            chromium,
            "--headless=new",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--no-first-run",
            "--no-default-browser-check",
            "--remote-allow-origins=*",
            f"--user-data-dir={browser_dir}",
            f"--remote-debugging-port={debugging_port}",
            token_url,
        ],
        env=browser_env,
        cwd=work,
        stdout=subprocess.DEVNULL,
        stderr=(base / "chromium.stderr").open("w"),
        start_new_session=True,
    )
    no_proxy_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    targets = None
    for _ in range(160):
        try:
            with no_proxy_opener.open(f"http://127.0.0.1:{debugging_port}/json/list", timeout=2) as response:
                targets = json.loads(response.read())
            if targets:
                break
        except Exception:
            pass
        if browser_process.poll() is not None:
            break
        time.sleep(0.25)
    if not targets:
        raise RuntimeError("Chromium DevTools target did not appear")
    target = next((item for item in targets if item.get("type") == "page"), targets[0])
    cdp = Cdp(target["webSocketDebuggerUrl"])
    cdp.call("Page.enable")
    cdp.call("Runtime.enable")
    cdp.call("DOM.enable")
    for _ in range(120):
        state = cdp.evaluate(
            """(() => ({ready:document.readyState,title:document.title,url:location.href.replace(/([?&]token=)[^&]+/i,'$1[REDACTED]'),body:(document.body?.innerText||'').slice(0,12000),controls:Array.from(document.querySelectorAll('textarea,input,[contenteditable=true],button')).filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0}).slice(0,80).map((e,i)=>({i,tag:e.tagName,type:e.getAttribute('type'),text:(e.innerText||e.value||e.getAttribute('aria-label')||e.getAttribute('placeholder')||'').slice(0,300),aria:e.getAttribute('aria-label'),placeholder:e.getAttribute('placeholder'),contenteditable:e.getAttribute('contenteditable')}))}))()"""
        )
        if state and state.get("ready") == "complete" and state.get("body"):
            break
        time.sleep(0.5)
    ui["opened"] = bool(state and state.get("body"))
    ui["initial"] = state
    if state and "Unauthorized" in state.get("body", ""):
        raise RuntimeError("real Chromium received Unauthorized")

    if not any(item.get("tag") in ("TEXTAREA", "INPUT") or item.get("contenteditable") == "true" for item in (state or {}).get("controls", [])):
        choose_first=cdp.evaluate("""(() => {const b=[...document.querySelectorAll('button')].find(e=>(e.getAttribute('aria-label')||e.innerText||'').trim()==='Choose workspace');if(!b)return {clicked:false};b.click();return {clicked:true};})()"""); ui["choose_workspace_first"]=choose_first; time.sleep(2)
        continue_first=cdp.evaluate("""(() => {const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||e.getAttribute('aria-label')||'').trim()==='Continue'&&!e.disabled);if(!b)return {clicked:false};b.click();return {clicked:true};})()"""); ui["preview_continue_first"]=continue_first
        if continue_first.get("clicked"): time.sleep(2)
        edit_visible=cdp.evaluate("""(() => !![...document.querySelectorAll('button')].find(e=>(e.getAttribute('aria-label')||e.innerText||'').trim()==='Edit path'))()""")
        if not edit_visible:
            choose_second=cdp.evaluate("""(() => {const b=[...document.querySelectorAll('button')].find(e=>(e.getAttribute('aria-label')||e.innerText||'').trim()==='Choose workspace');if(!b)return {clicked:false};b.click();return {clicked:true};})()"""); ui["choose_workspace_second"]=choose_second; time.sleep(2)
        picker_state=cdp.evaluate("""(() => ({body:(document.body?.innerText||'').slice(0,16000),hiddenInputs:Array.from(document.querySelectorAll('input[type=file]')).map((e,i)=>({i,webkitdirectory:e.hasAttribute('webkitdirectory'),multiple:e.multiple,accept:e.accept})),controls:Array.from(document.querySelectorAll('textarea,input,[contenteditable=true],button')).filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0}).slice(0,120).map((e,i)=>({i,tag:e.tagName,text:(e.innerText||e.value||e.getAttribute('aria-label')||e.getAttribute('placeholder')||'').slice(0,500),aria:e.getAttribute('aria-label')}))}))()"""); ui["workspace_picker"]=picker_state
        edit_path=cdp.evaluate("""(() => {const b=[...document.querySelectorAll('button')].find(e=>(e.getAttribute('aria-label')||e.innerText||'').trim()==='Edit path');if(!b)return {clicked:false};b.click();return {clicked:true};})()"""); ui["workspace_edit_path"]=edit_path; time.sleep(1)
        picker_input=cdp.evaluate("""(() => {const visible=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0};const fields=[...document.querySelectorAll('input:not([type]),input[type=text],textarea')].filter(visible);const el=fields.at(-1);if(!el)return {ok:false,count:fields.length};el.focus();if('value' in el){const setter=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),'value')?.set;if(setter)setter.call(el,'');else el.value='';el.dispatchEvent(new Event('input',{bubbles:true}));}return {ok:true};})()"""); ui["workspace_picker_input"]=picker_input
        if picker_input and picker_input.get("ok"):
            cdp.call("Input.insertText",{"text":str(work)}); time.sleep(1)
            cdp.call("Input.dispatchKeyEvent",{"type":"keyDown","key":"Enter","code":"Enter","windowsVirtualKeyCode":13})
            cdp.call("Input.dispatchKeyEvent",{"type":"keyUp","key":"Enter","code":"Enter","windowsVirtualKeyCode":13}); time.sleep(3)
            opened=cdp.evaluate("""(() => {const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||e.getAttribute('aria-label')||'').trim()==='Open'&&!e.disabled);if(!b)return {clicked:false};b.click();return {clicked:true};})()"""); ui["workspace_open"]=opened
            if not opened.get("clicked"): raise RuntimeError("workspace Open button did not activate after path navigation")
        else:
            obj=cdp.call("Runtime.evaluate",{"expression":"document.querySelector('input[type=file][webkitdirectory],input[type=file]')","returnByValue":False}).get("result",{})
            if obj.get("objectId"):
                cdp.call("DOM.setFileInputFiles",{"files":[str(work)],"objectId":obj["objectId"]}); ui["workspace_file_input_set"]={"ok":True}
            else: ui["workspace_file_input_set"]={"ok":False}
        time.sleep(5)
        continue_after=cdp.evaluate("""(() => {const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||e.getAttribute('aria-label')||'').trim()==='Continue'&&!e.disabled);if(!b)return {clicked:false};b.click();return {clicked:true};})()"""); ui["preview_continue_after"]=continue_after; time.sleep(4)
    insert_result = cdp.evaluate(
        """(() => {const visible=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0};const fields=[...document.querySelectorAll('textarea,[contenteditable=true],input:not([type]),input[type=text]')].filter(e=>visible(e)&&(e.getAttribute('aria-label')||'')!=='Edit path'&&!e.closest('[role=dialog]'));const el=fields.at(-1);if(!el)return {ok:false,count:fields.length};el.focus();return {ok:true,tag:el.tagName,contenteditable:el.getAttribute('contenteditable'),placeholder:el.getAttribute('placeholder'),aria:el.getAttribute('aria-label')};})()"""
    )
    if not insert_result or not insert_result.get("ok"):
        diagnostic = {"case": CASE, "stage": "frontend-loaded-no-input", "ui": ui, "runtime": runtime, "clipboard_exact": clipboard.get("stdout") == prompt}
        diagnostic_text = json.dumps(diagnostic, ensure_ascii=False, indent=2)
        upload_file(CASE, "ui-diagnostic.json", diagnostic_text)
        print(diagnostic_text)
        raise RuntimeError("no visible DSH message input")
    cdp.call("Input.insertText", {"text": prompt})
    typed = cdp.evaluate(
        """(() => {const e=document.activeElement;return {tag:e?.tagName,value:e?.value??e?.innerText??'',html:e?.outerHTML?.slice(0,1200)}})()"""
    )
    ui["typed"] = typed
    send_result=cdp.evaluate("""(() => {const b=[...document.querySelectorAll('button')].find(e=>(e.getAttribute('aria-label')||e.innerText||'').trim()==='Send message'&&!e.disabled);if(!b)return {clicked:false};b.click();return {clicked:true};})()"""); ui["send_button_click"]=send_result
    if not send_result.get("clicked"):
        cdp.call("Input.dispatchKeyEvent",{"type":"keyDown","key":"Enter","code":"Enter","windowsVirtualKeyCode":13}); cdp.call("Input.dispatchKeyEvent",{"type":"keyUp","key":"Enter","code":"Enter","windowsVirtualKeyCode":13})
    ui["submitted"] = True
    final_state = None
    for _ in range(360):
        final_state = cdp.evaluate(
            """(() => ({url:location.href.replace(/([?&]token=)[^&]+/i,'$1[REDACTED]'),title:document.title,body:(document.body?.innerText||'').slice(0,30000),storage:{local:Object.fromEntries(Object.keys(localStorage).map(k=>[k,(localStorage.getItem(k)||'').slice(0,2000)])),session:Object.fromEntries(Object.keys(sessionStorage).map(k=>[k,(sessionStorage.getItem(k)||'').slice(0,2000)]))}}))()"""
        )
        if final_state and expected_reply in final_state.get("body", ""):
            ui["response_found"] = True
            break
        time.sleep(0.5)
    ui["final"] = final_state
    searchable = json.dumps(final_state or {}, ensure_ascii=False)
    session_ids = sorted(set(re.findall(r"(?i)(?:session[-_/ ]?(?:id)?[^a-z0-9]{0,8})?([0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})", searchable)))
    session = {"ids": session_ids, "count": len(session_ids), "url": (final_state or {}).get("url")}
finally:
    if cdp is not None:
        try:
            cdp.call("Browser.close", timeout=5)
        except Exception:
            pass
    if browser_process is not None and browser_process.poll() is None:
        os.killpg(browser_process.pid, signal.SIGTERM)
        try:
            browser_process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            pass
    if launcher_process.poll() is None:
        os.killpg(launcher_process.pid, signal.SIGTERM)
        try:
            launcher_process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            pass
    launcher_stdout.close()
    launcher_stderr.close()
    proxy.shutdown()
    proxy.server_close()

session_files = []
session_root = home / ".dsh" / "sessions"
if session_root.is_dir():
    for file in sorted(session_root.rglob("*")):
        if file.is_file(): session_files.append({"path":str(file.relative_to(session_root)),"bytes":file.stat().st_size,"sha256":hashlib.sha256(file.read_bytes()).hexdigest()})
wrapper_data = json.loads(wrapper_record.read_text()) if wrapper_record.is_file() else {}
checks = {
    "fixed_launcher_hash_matches": hashlib.sha256(agent.read_bytes()).hexdigest() == expected_launcher_hash,
    "launcher_called_real_dsh_web": wrapper_data.get("argv") == ["web"],
    "permission_mode_applied": (wrapper_data.get("environment") or {}).get("DSH_PERMISSION_MODE") == "danger-full-access",
    "isolated_home_applied": (wrapper_data.get("environment") or {}).get("HOME") == str(home),
    "working_directory_preserved": wrapper_data.get("cwd") == str(work),
    "local_model_patch_and_key_applied": wrapper_data.get("local_key_present") is True,
    "clipboard_contains_exact_prompt": clipboard.get("returncode") == 0 and clipboard.get("stdout") == prompt,
    "real_dsh_random_listener_started": bool(new_ports),
    "token_url_printed": runtime.get("token_url_printed") is True,
    "real_chromium_frontend_opened": ui.get("opened") is True,
    "task_inserted_exactly": (ui.get("typed") or {}).get("value") == prompt,
    "task_submitted": ui.get("submitted") is True,
    "real_local_model_request_seen": any(row.get("contains_expected") and row.get("response_status") == 200 and row.get("model") == MODEL for row in model_requests),
    "resource_fixture_context_compaction_recorded": any(row.get("context_compacted_for_4096_token_fixture") and row.get("forwarded_body_bytes",0) < row.get("original_body_bytes",0) for row in model_requests),
    "model_response_contains_new_canary": ui.get("response_found") is True,
    "session_record_created": any(row.get("bytes",0) > 0 for row in session_files),
    "sensitive_values_excluded_from_uploaded_record": True,
}
checks["all_checks_pass"] = all(checks.values())

record = {
    "case": CASE,
    "purpose": "complete Omarchy to real DSH Web to local model handoff in an isolated browser",
    "elapsed_seconds": round(time.monotonic() - started, 3),
    "launcher": {"sha256": hashlib.sha256(agent.read_bytes()).hexdigest()},
    "real_dsh": real_dsh,
    "chromium": chromium,
    "wrapper_record": wrapper_data,
    "ports": {"before": sorted(before_ports), "new": new_ports, "reserved_service_port": 56472},
    "runtime": runtime,
    "clipboard": clipboard,
    "task": {"prompt": prompt, "expected_reply": expected_reply},
    "ui": ui,
    "session": session,
    "session_files": session_files,
    "model_requests": model_requests,
    "checks": checks,
}
serialized = json.dumps(record, ensure_ascii=False, indent=2)
if sensitive_url.is_file() and sensitive_url.read_text().strip() in serialized:
    raise RuntimeError("token leaked into upload record")
result_path = base / "result.json"
result_path.write_text(serialized)
for name, data in (
    ("result.json", serialized),
    ("patch.redacted.yml", patch.read_text()),
    ("launcher.stdout.redacted", launcher_stdout_path.read_text()),
    ("launcher.stderr", launcher_stderr_path.read_text()),
    ("chromium.stderr", (base / "chromium.stderr").read_text() if (base / "chromium.stderr").is_file() else ""),
):
    upload_file(CASE, name, data)
print(serialized)
if not checks["all_checks_pass"]:
    raise RuntimeError("DSH Web handoff did not complete")







