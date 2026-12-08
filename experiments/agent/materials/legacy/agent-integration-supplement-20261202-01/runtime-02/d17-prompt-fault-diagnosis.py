import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
def strings(value):
    if isinstance(value,str):yield value
    elif isinstance(value,list):
        for v in value:yield from strings(v)
    elif isinstance(value,dict):
        for v in value.values():yield from strings(v)
for label in ['adapter-real-cline','adapter-fixed-opencode','adapter-fixed-goose']:
    events=json.loads((ROOT/'cases'/label/'requests.json').read_text())
    for e in events:
        user=[s for m in e['body'].get('messages',[]) if m.get('role')=='user' for s in strings(m.get('content'))]
        print('PROMPT_INSPECTION',label,json.dumps({'request':e['request'],'user_texts':user,'tool_names':[t.get('function',{}).get('name') for t in e['body'].get('tools',[])]}))
for scenario in ['429-once','timeout-once','malformed-once']:
    events=json.loads((ROOT/'cases'/('fault-goose-'+scenario)/'recovery-requests.json').read_text())
    print('GOOSE_FAULT_PHASES',scenario,json.dumps([{'scenario':e['scenario'],'request':e['request'],'status':e.get('status'),'tools_count':len(e['body'].get('tools',[])),'messages':e['body'].get('messages',[])[:2] if not e['body'].get('tools') else 'task request'} for e in events]))
