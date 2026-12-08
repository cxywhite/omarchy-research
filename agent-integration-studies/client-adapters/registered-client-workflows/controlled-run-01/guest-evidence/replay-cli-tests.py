#!/usr/bin/python3
"""Run the two real CLI clients against local synthetic model endpoints."""
import pathlib,sys,json,uuid
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from lab import case_env,write_new,run
from mock_provider import MockProvider,KEY,MARKER
label="replay-"+uuid.uuid4().hex[:12]
summary=[]
for agent in ["opencode","goose"]:
    folder,env=case_env(label+"-"+agent)
    with MockProvider() as provider:
        env.update({"HTTP_PROXY":provider.url,"HTTPS_PROXY":provider.url,"ALL_PROXY":provider.url,"NO_PROXY":"127.0.0.1,localhost","http_proxy":provider.url,"https_proxy":provider.url,"no_proxy":"127.0.0.1,localhost"})
        prompt="OMARCHY_PROTOCOL_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."
        binary=str(ROOT/"portable"/agent/agent)
        if agent=="opencode":
            env["OPENCODE_CONFIG_CONTENT"]=json.dumps({"$schema":"https://opencode.ai/config.json","autoupdate":False,"share":"disabled","permission":{"*":"deny"},"provider":{"fixture":{"npm":"@ai-sdk/openai-compatible","name":"Synthetic fixture","options":{"baseURL":provider.url+"/v1","apiKey":KEY},"models":{"fixture-model":{"name":"fixture-model","limit":{"context":32768,"output":2048}}}}},"model":"fixture/fixture-model"})
            args=[binary,"--pure","run","--format","json","--model","fixture/fixture-model","--title","Omarchy integration replay",prompt]
        else:
            env.update({"GOOSE_PROVIDER":"openai","GOOSE_MODEL":"gpt-4o","OPENAI_HOST":provider.url,"OPENAI_BASE_URL":provider.url+"/v1","OPENAI_API_KEY":KEY,"GOOSE_MODE":"chat"})
            args=[binary,"run","--no-profile","--no-session","--output-format","json","--provider","openai","--model","gpt-4o","--text",prompt]
        print("TEST_ENVIRONMENT "+json.dumps(env,sort_keys=True),flush=True)
        result=run(args,env,folder/"work",timeout=60)
        answers=[]
        if agent=="opencode":
            for line in result["stdout"].splitlines():
                try:event=json.loads(line)
                except ValueError:continue
                if event.get("type")=="text":answers.append(event.get("part",{}).get("text",""))
        else:
            text=result["stdout"];index=text.find('{\n  "messages"')
            if index>=0:
                obj=json.loads(text[index:])
                for msg in obj.get("messages",[]):
                    if msg.get("role")=="assistant":
                        answers.extend(c.get("text","") for c in msg.get("content",[]) if c.get("type")=="text")
        result["requests"]=provider.events
        result["passed"]=result["exit_code"]==0 and MARKER in answers
        write_new(folder/"result.json",json.dumps(result,ensure_ascii=False,indent=2))
        print("PROVIDER_EVENTS "+json.dumps(provider.events),flush=True)
        print("RESULT "+agent+" "+("PASS" if result["passed"] else "FAIL")+" "+str(folder/"result.json"),flush=True)
        summary.append({"agent":agent,"passed":result["passed"],"path":str(folder/"result.json")})
print("REPLAY_SUMMARY "+json.dumps(summary),flush=True)
if not all(x["passed"] for x in summary):raise SystemExit(1)
