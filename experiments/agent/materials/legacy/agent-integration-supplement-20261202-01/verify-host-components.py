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
