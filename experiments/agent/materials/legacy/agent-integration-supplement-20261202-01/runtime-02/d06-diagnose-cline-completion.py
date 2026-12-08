import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup import *
p=ROOT/'cases/mcp-first-cline'
requests=json.loads((p/'requests.json').read_text())
for index in [0,1,2,3,-1]:
    event=requests[index]
    print('REQUEST',index,'TOOL_NAMES',[t.get('function',{}).get('name') for t in event['body'].get('tools',[])])
    print('LAST_MESSAGES',json.dumps(event['body'].get('messages',[])[-4:])[:10000])
print('INPUT_FILES',json.dumps({name:(p/'work'/name).read_text() for name in ['input.log','input-config.json','summary.json','tool-calls.jsonl']}))
print('MCP_CONFIG',(p/'home/.cline/data/settings/cline_mcp_settings.json').read_text())
for agent in ['opencode','goose','cline']:
    events=json.loads((ROOT/'cases'/('discovery-'+agent)/'requests.json').read_text())
    print('SKILL_OBSERVATION',agent,[(t.get('function',{}).get('name'),'lab-omarchy-supplement' in json.dumps(t)) for e in events for t in e['body'].get('tools',[]) if 'skill' in t.get('function',{}).get('name','')])
print('ROOT_EXISTS',ROOT.exists())
