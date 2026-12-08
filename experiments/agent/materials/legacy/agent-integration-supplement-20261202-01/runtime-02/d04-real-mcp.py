import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup import *
results=[]
for agent in ['opencode','goose']:
    p,env,argv=prepare(agent,'mcp-first-'+agent,scenario='tools',tools=True)
    result=run('mcp-first-'+agent,argv+['Read the isolated test log, check the test configuration, and write a summary using only the three fixture MCP tools.'],env,p/'work',timeout=75)
    events=capture(p)
    calls=p/'work/tool-calls.jsonl'
    summary=p/'work/summary.json'
    item={'agent':agent,'exit_code':result['exit_code'],'timed_out':result['timed_out'],'tool_calls':calls.read_text() if calls.exists() else None,'summary':json.loads(summary.read_text()) if summary.exists() else None,'requests':len(events)}
    results.append(item)
    print('MCP_RESULT',json.dumps(item))
p,env=case('cline-mcp-add-help','cline')
run('cline-mcp-add-help',PROGRAMS['cline']+['mcp','add','--help'],env,p/'work',timeout=30)
write(ROOT/'evidence/mcp-first-results.json',json.dumps(results,indent=2))
