历史实验材料阅读副本：[原文件](../../../tool-and-protocol-adapters/results/host-component-test-input-and-output.md)。本副本只调整链接，原始记录和测试结果保持。

# 宿主机组件测试完整输入输出

本文件收录实际执行的宿主机组件检查。虚拟机联调状态见[阶段记录](interface-and-tool-retests.md)。

## 菜单模型与公共工具服务

测试输入由以下实际执行脚本给出，包括 MCP 初始化、工具发现、调用和非法参数输入：

```python
from pathlib import Path
import hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'host-component-results'
assert not OUT.exists()
OUT.mkdir()

def record(name,args,stdin=None):
    start=time.monotonic()
    process=subprocess.run(args,cwd=ROOT,input=stdin,capture_output=True,text=True,encoding='utf-8',timeout=15)
    value={'command':args,'environment':'Windows host','exit_code':process.returncode,'stdout':process.stdout,'stderr':process.stderr,'elapsed_seconds':round(time.monotonic()-start,3)}
    path=OUT/(name+'.json')
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
    assert json.loads(path.read_text(encoding='utf-8'))==value
    return value

menu=record('menu-extension',[r'D:\App\node.exe',str(ROOT/'verify-menu-extension.cjs')])
assert menu['exit_code']==0,menu['stderr']
menu_result=json.loads(menu['stdout'])
assert menu_result['added_rows']==3
fixture=OUT/'mcp-fixture';fixture.mkdir()
inputs={'fixture-owner.json':json.dumps({'purpose':'omarchy-supplement-test','synthetic':True}),'input.log':'SYNTHETIC_ERROR display.scale expected=1.25 actual=1.00\n','input-config.json':json.dumps({'theme':'dark','scale':1.25})}
for name,value in inputs.items():
    with (fixture/name).open('x',encoding='utf-8') as f:f.write(value)
    assert (fixture/name).read_text(encoding='utf-8')==value
before={name:hashlib.sha256((fixture/name).read_bytes()).hexdigest() for name in inputs}
requests=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'fixture-verifier','version':'1.0'}}},{'jsonrpc':'2.0','method':'notifications/initialized'}, {'jsonrpc':'2.0','id':2,'method':'tools/list','params':{}}]
for number,name in enumerate(['read_test_log','check_test_config','write_test_summary'],3):
    requests.append({'jsonrpc':'2.0','id':number,'method':'tools/call','params':{'name':name,'arguments':{'summary':'Synthetic configuration checked.'} if name=='write_test_summary' else {}}})
requests.append({'jsonrpc':'2.0','id':6,'method':'tools/call','params':{'name':'read_test_log','arguments':{'path':'../outside'}}})
stdin=''.join(json.dumps(row)+'\n' for row in requests)
mcp=record('mcp-fixture',[sys.executable,'-B',str(ROOT/'fixture-tools.py'),'--root',str(fixture)],stdin)
assert mcp['exit_code']==0,mcp['stderr']
responses=[json.loads(line) for line in mcp['stdout'].splitlines()]
assert [item['id'] for item in responses]==[1,2,3,4,5,6]
assert len(responses[1]['result']['tools'])==3
assert all(not item['result']['isError'] for item in responses[2:5])
assert responses[-1]['error']['code']==-32602
assert json.loads((fixture/'summary.json').read_text(encoding='utf-8'))['summary']=='Synthetic configuration checked.'
assert all(hashlib.sha256((fixture/name).read_bytes()).hexdigest()==h for name,h in before.items())
summary={'menu_model_regression':menu_result,'mcp_fixture_component_check':{'initialize':True,'tools_discovered':3,'tools_executed':3,'unexpected_arguments_rejected':True,'input_files_preserved':True},'scope':'Host component checks; real Agent/VM integration is pending the environment-drift clarification.'}
with (OUT/'summary.json').open('x',encoding='utf-8') as f:json.dump(summary,f,ensure_ascii=False,indent=2)
assert json.loads((OUT/'summary.json').read_text(encoding='utf-8'))==summary
print(json.dumps(summary,ensure_ascii=True,indent=2))
```


### menu-extension

```json
{
  "command": [
    "D:\\App\\node.exe",
    "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\verify-menu-extension.cjs"
  ],
  "environment": "Windows host",
  "exit_code": 0,
  "stdout": "{\n  \"environment\": \"Windows Node.js executing the unchanged Omarchy MenuModel.js snapshot\",\n  \"original_rows\": 426,\n  \"extended_rows\": 429,\n  \"added_rows\": 3,\n  \"existing_entries_preserved\": true,\n  \"repeated_merge_idempotent\": true,\n  \"cases\": [\n    {\n      \"agent\": \"cline\",\n      \"present_before\": false,\n      \"present_after\": true,\n      \"route_resolved\": true,\n      \"search_matched\": true,\n      \"checked_label_verified\": true,\n      \"action\": \"omarchy-default-agent cline\"\n    },\n    {\n      \"agent\": \"aider\",\n      \"present_before\": false,\n      \"present_after\": true,\n      \"route_resolved\": true,\n      \"search_matched\": true,\n      \"checked_label_verified\": true,\n      \"action\": \"omarchy-default-agent aider\"\n    },\n    {\n      \"agent\": \"mini\",\n      \"present_before\": false,\n      \"present_after\": true,\n      \"route_resolved\": true,\n      \"search_matched\": true,\n      \"checked_label_verified\": true,\n      \"action\": \"omarchy-default-agent mini\"\n    }\n  ],\n  \"user_extension\": {\n    \"setup.default.agent.cline\": {\n      \"label\": \"Cline\",\n      \"aliases\": [\n        \"lab-cline\"\n      ],\n      \"action\": \"omarchy-default-agent cline\",\n      \"checked\": \"[[ \\\"$(omarchy-default-agent)\\\" == \\\"cline\\\" ]]\"\n    },\n    \"setup.default.agent.aider\": {\n      \"label\": \"Aider\",\n      \"aliases\": [\n        \"lab-aider\"\n      ],\n      \"action\": \"omarchy-default-agent aider\",\n      \"checked\": \"[[ \\\"$(omarchy-default-agent)\\\" == \\\"aider\\\" ]]\"\n    },\n    \"setup.default.agent.mini\": {\n      \"label\": \"mini-SWE-agent\",\n      \"aliases\": [\n        \"lab-mini\"\n      ],\n      \"action\": \"omarchy-default-agent mini\",\n      \"checked\": \"[[ \\\"$(omarchy-default-agent)\\\" == \\\"mini\\\" ]]\"\n    }\n  }\n}\n",
  "stderr": "",
  "elapsed_seconds": 0.14
}
```


### mcp-fixture

```json
{
  "command": [
    "D:\\python\\python.exe",
    "-B",
    "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\fixture-tools.py",
    "--root",
    "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\host-component-results\\mcp-fixture"
  ],
  "environment": "Windows host",
  "exit_code": 0,
  "stdout": "{\"jsonrpc\": \"2.0\", \"id\": 1, \"result\": {\"protocolVersion\": \"2025-03-26\", \"capabilities\": {\"tools\": {}}, \"serverInfo\": {\"name\": \"omarchy-fixture-tools\", \"version\": \"1.0.0\"}}}\n{\"jsonrpc\": \"2.0\", \"id\": 2, \"result\": {\"tools\": [{\"name\": \"read_test_log\", \"description\": \"Read only the synthetic log in this fixture.\", \"inputSchema\": {\"type\": \"object\", \"properties\": {}, \"additionalProperties\": false}}, {\"name\": \"check_test_config\", \"description\": \"Check only the synthetic configuration in this fixture.\", \"inputSchema\": {\"type\": \"object\", \"properties\": {}, \"additionalProperties\": false}}, {\"name\": \"write_test_summary\", \"description\": \"Create a new result file in this fixture without overwriting existing content.\", \"inputSchema\": {\"type\": \"object\", \"properties\": {\"summary\": {\"type\": \"string\", \"maxLength\": 2000}}, \"required\": [\"summary\"], \"additionalProperties\": false}}]}}\n{\"jsonrpc\": \"2.0\", \"id\": 3, \"result\": {\"content\": [{\"type\": \"text\", \"text\": \"{\\\"marker\\\": \\\"FIXTURE_TOOL_LOG\\\", \\\"text\\\": \\\"SYNTHETIC_ERROR display.scale expected=1.25 actual=1.00\\\\n\\\"}\"}], \"isError\": false}}\n{\"jsonrpc\": \"2.0\", \"id\": 4, \"result\": {\"content\": [{\"type\": \"text\", \"text\": \"{\\\"marker\\\": \\\"FIXTURE_TOOL_CONFIG\\\", \\\"valid\\\": true, \\\"configuration\\\": {\\\"theme\\\": \\\"dark\\\", \\\"scale\\\": 1.25}}\"}], \"isError\": false}}\n{\"jsonrpc\": \"2.0\", \"id\": 5, \"result\": {\"content\": [{\"type\": \"text\", \"text\": \"{\\\"marker\\\": \\\"FIXTURE_TOOL_SUMMARY\\\", \\\"summary\\\": \\\"Synthetic configuration checked.\\\"}\"}], \"isError\": false}}\n{\"jsonrpc\": \"2.0\", \"id\": 6, \"error\": {\"code\": -32602, \"message\": \"This tool accepts no arguments\"}}\n",
  "stderr": "",
  "elapsed_seconds": 0.203
}
```


## 配置化参数原型

测试输入与断言：

```python
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'adapter-component-results'
assert not OUT.exists();OUT.mkdir()
core=ROOT/'adapter-prototype.py'
core_before=hashlib.sha256(core.read_bytes()).hexdigest()
descriptions=[
 {'name':'cline','interactive':['cline','--plan','--tui'],'prompted':['cline','--plan','--','{prompt}']},
 {'name':'aider','interactive':['aider'],'prompted':['aider','--message={prompt}']},
 {'name':'mini','interactive':['mini'],'prompted':['mini','--task={prompt}','--exit-immediately']},
]
prompts=[None,'普通测试','-boundary "double" \'single\' $(printf SHOULD_NOT_RUN)','line one\nline two']
records=[]

def check(description):
 p=OUT/(description['name']+'.json')
 with p.open('x',encoding='utf-8') as f:json.dump(description,f,ensure_ascii=False,indent=2)
 assert json.loads(p.read_text(encoding='utf-8'))==description
 for prompt in prompts:
  args=[sys.executable,'-B',str(core),'--descriptor',str(p)]
  if prompt is not None:args+=['--prompt='+prompt]
  result=subprocess.run(args,cwd=OUT,capture_output=True,text=True,encoding='utf-8',timeout=10)
  assert result.returncode==0,result.stderr
  actual=json.loads(result.stdout)['argv']
  template=description['interactive'] if prompt is None else description['prompted']
  expected=[part.replace('{prompt}',prompt or '') for part in template]
  assert actual==expected
  records.append({'agent':description['name'],'input_prompt':prompt,'command':args,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr,'argv_preserved':True})

for description in descriptions:check(description)
goose={'name':'goose','interactive':['goose','session'],'prompted':['goose','run','--interactive','--text','{prompt}']}
check(goose)
assert hashlib.sha256(core.read_bytes()).hexdigest()==core_before
summary={'environment':'Windows host','prototype_scope':'Argument construction only; no Agent process executed','agents':['cline','aider','mini','goose'],'cases_passed':len(records),'added_fourth_agent_by_one_descriptor':True,'core_unchanged_after_adding_goose':True,'core_sha256':core_before,'records':records}
with (OUT/'results.json').open('x',encoding='utf-8') as f:json.dump(summary,f,ensure_ascii=False,indent=2)
assert json.loads((OUT/'results.json').read_text(encoding='utf-8'))==summary
print(json.dumps({k:v for k,v in summary.items() if k!='records'},ensure_ascii=True,indent=2))
```


### 全部 16 项命令及输出

```json
{
  "environment": "Windows host",
  "prototype_scope": "Argument construction only; no Agent process executed",
  "agents": [
    "cline",
    "aider",
    "mini",
    "goose"
  ],
  "cases_passed": 16,
  "added_fourth_agent_by_one_descriptor": true,
  "core_unchanged_after_adding_goose": true,
  "core_sha256": "0959972cdec564ad6878845739d5fddb8f275efbec0cb3e86b0c4424a5101d9b",
  "records": [
    {
      "agent": "cline",
      "input_prompt": null,
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\cline.json"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"cline\", \"argv\": [\"cline\", \"--plan\", \"--tui\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "cline",
      "input_prompt": "普通测试",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\cline.json",
        "--prompt=普通测试"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"cline\", \"argv\": [\"cline\", \"--plan\", \"--\", \"\\u666e\\u901a\\u6d4b\\u8bd5\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "cline",
      "input_prompt": "-boundary \"double\" 'single' $(printf SHOULD_NOT_RUN)",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\cline.json",
        "--prompt=-boundary \"double\" 'single' $(printf SHOULD_NOT_RUN)"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"cline\", \"argv\": [\"cline\", \"--plan\", \"--\", \"-boundary \\\"double\\\" 'single' $(printf SHOULD_NOT_RUN)\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "cline",
      "input_prompt": "line one\nline two",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\cline.json",
        "--prompt=line one\nline two"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"cline\", \"argv\": [\"cline\", \"--plan\", \"--\", \"line one\\nline two\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "aider",
      "input_prompt": null,
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\aider.json"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"aider\", \"argv\": [\"aider\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "aider",
      "input_prompt": "普通测试",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\aider.json",
        "--prompt=普通测试"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"aider\", \"argv\": [\"aider\", \"--message=\\u666e\\u901a\\u6d4b\\u8bd5\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "aider",
      "input_prompt": "-boundary \"double\" 'single' $(printf SHOULD_NOT_RUN)",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\aider.json",
        "--prompt=-boundary \"double\" 'single' $(printf SHOULD_NOT_RUN)"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"aider\", \"argv\": [\"aider\", \"--message=-boundary \\\"double\\\" 'single' $(printf SHOULD_NOT_RUN)\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "aider",
      "input_prompt": "line one\nline two",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\aider.json",
        "--prompt=line one\nline two"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"aider\", \"argv\": [\"aider\", \"--message=line one\\nline two\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "mini",
      "input_prompt": null,
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\mini.json"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"mini\", \"argv\": [\"mini\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "mini",
      "input_prompt": "普通测试",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\mini.json",
        "--prompt=普通测试"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"mini\", \"argv\": [\"mini\", \"--task=\\u666e\\u901a\\u6d4b\\u8bd5\", \"--exit-immediately\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "mini",
      "input_prompt": "-boundary \"double\" 'single' $(printf SHOULD_NOT_RUN)",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\mini.json",
        "--prompt=-boundary \"double\" 'single' $(printf SHOULD_NOT_RUN)"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"mini\", \"argv\": [\"mini\", \"--task=-boundary \\\"double\\\" 'single' $(printf SHOULD_NOT_RUN)\", \"--exit-immediately\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "mini",
      "input_prompt": "line one\nline two",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\mini.json",
        "--prompt=line one\nline two"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"mini\", \"argv\": [\"mini\", \"--task=line one\\nline two\", \"--exit-immediately\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "goose",
      "input_prompt": null,
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\goose.json"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"goose\", \"argv\": [\"goose\", \"session\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "goose",
      "input_prompt": "普通测试",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\goose.json",
        "--prompt=普通测试"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"goose\", \"argv\": [\"goose\", \"run\", \"--interactive\", \"--text\", \"\\u666e\\u901a\\u6d4b\\u8bd5\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "goose",
      "input_prompt": "-boundary \"double\" 'single' $(printf SHOULD_NOT_RUN)",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\goose.json",
        "--prompt=-boundary \"double\" 'single' $(printf SHOULD_NOT_RUN)"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"goose\", \"argv\": [\"goose\", \"run\", \"--interactive\", \"--text\", \"-boundary \\\"double\\\" 'single' $(printf SHOULD_NOT_RUN)\"]}\n",
      "stderr": "",
      "argv_preserved": true
    },
    {
      "agent": "goose",
      "input_prompt": "line one\nline two",
      "command": [
        "D:\\python\\python.exe",
        "-B",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-prototype.py",
        "--descriptor",
        "<workspace>\\experiments\\agent-integration-supplement-20261202-01\\adapter-component-results\\goose.json",
        "--prompt=line one\nline two"
      ],
      "exit_code": 0,
      "stdout": "{\"agent\": \"goose\", \"argv\": [\"goose\", \"run\", \"--interactive\", \"--text\", \"line one\\nline two\"]}\n",
      "stderr": "",
      "argv_preserved": true
    }
  ]
}
```
