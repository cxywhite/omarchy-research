from lab import *
import urllib.request,urllib.parse
KEY='synthetic-fixture-not-a-real-key'
MARKER='OMARCHY_SUPPLEMENT_OK'

def api(path):
    url=json.loads((ROOT/'evidence/provider-ready-v2.json').read_text())['url']
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url+path,timeout=10) as response:return json.load(response)

def prepare(name,label,scenario='baseline',tools=False):
    p,env=case(label,name)
    origin=json.loads((ROOT/'evidence/provider-ready-v2.json').read_text())['url']
    prefix=origin+'/case/'+label+'/'+scenario
    for key in ['HTTP_PROXY','HTTPS_PROXY','http_proxy','https_proxy']:env[key]=origin
    if tools:
        for filename,value in {'fixture-owner.json':json.dumps({'purpose':'omarchy-supplement-test','synthetic':True}),'input.log':'SYNTHETIC_ERROR display.scale expected=1.25 actual=1.00\n','input-config.json':json.dumps({'theme':'dark','scale':1.25})}.items():write(p/'work'/filename,value)
    if name=='opencode':
        config={'$schema':'https://opencode.ai/config.json','autoupdate':False,'share':'disabled','permission':{'*':'deny','skill':'allow'},'provider':{'fixture':{'npm':'@ai-sdk/openai-compatible','name':'Synthetic fixture','options':{'baseURL':prefix+'/v1','apiKey':KEY,'timeout':5000},'models':{'fixture-model':{'name':'fixture-model','limit':{'context':32768,'output':2048}}}}},'model':'fixture/fixture-model'}
        if tools:
            config['mcp']={'fixture':{'type':'local','command':['/usr/bin/python3','-B',str(ROOT/'fixture-tools.py'),'--root',str(p/'work')],'enabled':True}}
            config['permission']['fixture_*']='allow'
        env['OPENCODE_CONFIG_CONTENT']=json.dumps(config)
        argv=PROGRAMS[name]+['--pure','run','--format','json','--model','fixture/fixture-model','--title','Omarchy supplementary fixture']
    elif name=='goose':
        env.update({'GOOSE_PROVIDER':'openai','GOOSE_MODEL':'gpt-4o','OPENAI_HOST':prefix,'OPENAI_BASE_URL':prefix+'/v1','OPENAI_API_KEY':KEY,'GOOSE_MODE':'auto' if tools else 'chat','GOOSE_DISABLE_KEYRING':'1'})
        argv=PROGRAMS[name]+['run','--no-profile','--no-session','--output-format','json','--provider','openai','--model','gpt-4o','--max-turns','6']
        if tools:argv+=['--with-extension','fixture:/usr/bin/python3 -B '+str(ROOT/'fixture-tools.py')+' --root '+str(p/'work')]
        argv+=['--text']
    elif name=='cline':
        auth=run(label+'-auth',PROGRAMS[name]+['auth','--provider','openai','--apikey',KEY,'--modelid','gpt-4o','--baseurl',prefix+'/v1'],env,p/'work',timeout=35)
        assert auth['exit_code']==0
        argv=PROGRAMS[name]+['--plan','--json','--timeout','25','--retries','1','--']
    else:raise ValueError(name)
    write(p/'runtime.json',json.dumps({'agent':name,'environment':env,'base_argv':argv,'api_base':prefix+'/v1'},indent=2))
    return p,env,argv

def capture(p,filename='requests.json'):
    events=api('/__events?case='+urllib.parse.quote(p.name))
    write(p/filename,json.dumps(events,indent=2))
    print('REQUEST_SUMMARY',p.name,json.dumps([{'scenario':e['scenario'],'status':e.get('status','in_flight'),'path':e['path'],'tool_names':[t.get('function',{}).get('name') for t in e['body'].get('tools',[])],'fixture_tool_call':e.get('fixture_tool_call'),'expected_tool_not_advertised':e.get('expected_tool_not_advertised')} for e in events]))
    return events
