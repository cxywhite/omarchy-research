import pathlib,json,subprocess
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
left=[]
for p in pathlib.Path("/proc").iterdir():
    if not p.name.isdigit():continue
    try:
        raw=(p/"cmdline").read_bytes()
        if str(root).encode() in raw and b"desktop-provider.py" not in raw:
            left.append({"pid":int(p.name),"command":raw.replace(b"\0",b" ").decode(errors="replace")})
    except (FileNotFoundError,PermissionError,ProcessLookupError):pass
print("LIVE_FIXTURE_CLIENT_PROCESSES",json.dumps(left))
assert not left,"Inspect live owned processes before ending local provider"
print("FINAL_OUTPUTS_BEFORE_WRITE",[(n,(root/n).exists()) for n in ["final-integrity.json","native-exits.json","replay-cli-tests.py"]])
assert not any((root/n).exists() for n in ["final-integrity.json","native-exits.json","replay-cli-tests.py"])

REPLAY_SOURCE='#!/usr/bin/python3\n"""Run the two real CLI clients against local synthetic model endpoints."""\nimport pathlib,sys,json,uuid\nROOT=pathlib.Path(__file__).resolve().parent\nsys.path.insert(0,str(ROOT))\nfrom lab import case_env,write_new,run\nfrom mock_provider import MockProvider,KEY,MARKER\nlabel="replay-"+uuid.uuid4().hex[:12]\nsummary=[]\nfor agent in ["opencode","goose"]:\n    folder,env=case_env(label+"-"+agent)\n    with MockProvider() as provider:\n        env.update({"HTTP_PROXY":provider.url,"HTTPS_PROXY":provider.url,"ALL_PROXY":provider.url,"NO_PROXY":"127.0.0.1,localhost","http_proxy":provider.url,"https_proxy":provider.url,"no_proxy":"127.0.0.1,localhost"})\n        prompt="OMARCHY_PROTOCOL_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."\n        binary=str(ROOT/"portable"/agent/agent)\n        if agent=="opencode":\n            env["OPENCODE_CONFIG_CONTENT"]=json.dumps({"$schema":"https://opencode.ai/config.json","autoupdate":False,"share":"disabled","permission":{"*":"deny"},"provider":{"fixture":{"npm":"@ai-sdk/openai-compatible","name":"Synthetic fixture","options":{"baseURL":provider.url+"/v1","apiKey":KEY},"models":{"fixture-model":{"name":"fixture-model","limit":{"context":32768,"output":2048}}}}},"model":"fixture/fixture-model"})\n            args=[binary,"--pure","run","--format","json","--model","fixture/fixture-model","--title","Omarchy integration replay",prompt]\n        else:\n            env.update({"GOOSE_PROVIDER":"openai","GOOSE_MODEL":"gpt-4o","OPENAI_HOST":provider.url,"OPENAI_BASE_URL":provider.url+"/v1","OPENAI_API_KEY":KEY,"GOOSE_MODE":"chat"})\n            args=[binary,"run","--no-profile","--no-session","--output-format","json","--provider","openai","--model","gpt-4o","--text",prompt]\n        print("TEST_ENVIRONMENT "+json.dumps(env,sort_keys=True),flush=True)\n        result=run(args,env,folder/"work",timeout=60)\n        answers=[]\n        if agent=="opencode":\n            for line in result["stdout"].splitlines():\n                try:event=json.loads(line)\n                except ValueError:continue\n                if event.get("type")=="text":answers.append(event.get("part",{}).get("text",""))\n        else:\n            text=result["stdout"];index=text.find(\'{\\n  "messages"\')\n            if index>=0:\n                obj=json.loads(text[index:])\n                for msg in obj.get("messages",[]):\n                    if msg.get("role")=="assistant":\n                        answers.extend(c.get("text","") for c in msg.get("content",[]) if c.get("type")=="text")\n        result["requests"]=provider.events\n        result["passed"]=result["exit_code"]==0 and MARKER in answers\n        write_new(folder/"result.json",json.dumps(result,ensure_ascii=False,indent=2))\n        print("PROVIDER_EVENTS "+json.dumps(provider.events),flush=True)\n        print("RESULT "+agent+" "+("PASS" if result["passed"] else "FAIL")+" "+str(folder/"result.json"),flush=True)\n        summary.append({"agent":agent,"passed":result["passed"],"path":str(folder/"result.json")})\nprint("REPLAY_SUMMARY "+json.dumps(summary),flush=True)\nif not all(x["passed"] for x in summary):raise SystemExit(1)\n'
import pathlib,sys,json,subprocess,time,hashlib,os,signal
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
sys.path.insert(0,str(root))
from lab import write_new,run
exits=[]
for label in ["opencode-native","goose-adapted"]:
    for folder in (root/label/"launches").iterdir():
        record=json.loads((folder/"launch.json").read_text())
        text=(folder/"terminal.log").read_text(errors="replace")
        import re
        match=re.search(r'COMMAND_EXIT_CODE="(-?[0-9]+)"',text)
        exits.append({"case":label,"argv":record["argv"],"exit_code":int(match.group(1)) if match else None,"log_closed":match is not None,"closure":"CLI exit" if match else "native terminal window close; client process absent"})
print("NATIVE_EXIT_SUMMARY",json.dumps(exits))

clients=json.loads(subprocess.check_output(["hyprctl","clients","-j"],text=True))
before={x["address"] for x in json.loads((root/"desktop-before.json").read_text())["clients"]}
print("REMAINING_TEST_WINDOWS",json.dumps([x["address"] for x in clients if x["address"] not in before]))
assert not any(x["address"] not in before for x in clients)
provider=json.loads((root/"provider-state.json").read_text())
proc=pathlib.Path("/proc")/str(provider["pid"])
actual=(proc/"cmdline").read_bytes().split(b"\0")
assert actual[:3]==[b"/usr/bin/python3",b"-B",str(root/"desktop-provider.py").encode()]
os.kill(provider["pid"],signal.SIGTERM)
for i in range(30):
    if '"action": "service_stopped"' in (root/"provider-events.jsonl").read_text():break
    time.sleep(0.1)
assert '"action": "service_stopped"' in (root/"provider-events.jsonl").read_text()
print("OWNED_PROVIDER_STOPPED",provider["pid"])
original_workspace=json.loads((root/"desktop-before.json").read_text())["active_workspace"]["id"]
p=subprocess.run(["hyprctl","eval","hl.dispatch(hl.dsp.focus({workspace="+str(original_workspace)+"}))"],capture_output=True,text=True)
print("RESTORE_WORKSPACE",original_workspace,p.stdout,p.returncode)
assert p.returncode==0
checks=[]
for path,digest in json.loads((root/"before-hashes.json").read_text()).items():
    now=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
    checks.append({"path":path,"before":digest,"after":now,"unchanged":now==digest})
assert all(x["unchanged"] for x in checks)
write_new(root/"final-integrity.json",json.dumps(checks,indent=2))
write_new(root/"native-exits.json",json.dumps(exits,indent=2))
print("SYSTEM_INTEGRITY",json.dumps(checks))
source=REPLAY_SOURCE
compile(source,"replay-cli-tests.py","exec")
write_new(root/"replay-cli-tests.py",source)
env={"PATH":"/usr/bin:/bin","PYTHONDONTWRITEBYTECODE":"1","LANG":"C.UTF-8"}
r=run(["/usr/bin/python3","-B",str(root/"replay-cli-tests.py")],env,root,timeout=140)
write_new(root/"replay-validation.json",json.dumps(r,indent=2))
assert r["exit_code"]==0
