import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup import *
p,env,argv=prepare('cline','mcp-first-cline',scenario='tools',tools=True)
install=run('cline-mcp-install',PROGRAMS['cline']+['mcp','add','--yes','--json','--transport','stdio','fixture','--','/usr/bin/python3','-B',str(ROOT/'fixture-tools.py'),'--root',str(p/'work')],env,p/'work',timeout=40)
print('CLINE_CONFIG_FILES',json.dumps([str(f.relative_to(p)) for f in (p/'home').rglob('*') if f.is_file()]))
if install['exit_code']==0:
    argv=PROGRAMS['cline']+['--json','--timeout','40','--retries','1','--auto-approve','true','--']
    result=run('mcp-first-cline',argv+['Read the isolated test log, check the test configuration, and write a summary using only the three fixture MCP tools.'],env,p/'work',timeout=70)
    events=capture(p)
    calls=p/'work/tool-calls.jsonl';summary=p/'work/summary.json'
    item={'agent':'cline','exit_code':result['exit_code'],'tool_calls':calls.read_text() if calls.exists() else None,'summary':json.loads(summary.read_text()) if summary.exists() else None,'requests':len(events)}
    write(ROOT/'evidence/mcp-cline-result.json',json.dumps(item,indent=2))
    print('MCP_RESULT',json.dumps(item))
for agent in ['opencode','goose','cline']:
    p,env,argv=prepare(agent,'discovery-'+agent)
    marker='RULE_'+agent.upper()+'_9ca824';skillname='lab-omarchy-supplement';description='SKILL_DISCOVERY_82b6a9';body='SKILL_BODY_c1974a'
    skilldir=p/'home/.agents/skills'/skillname;skilldir.mkdir(parents=True)
    write(skilldir/'SKILL.md','---\nname: '+skillname+'\ndescription: '+description+'\n---\n\n'+body+'\nThis is an isolated skill fixture.\n')
    write(p/'work/AGENTS.md','# Isolated project instructions\n'+marker+'\n')
    if agent=='opencode':
        run('discovery-opencode-skill',PROGRAMS[agent]+['--pure','debug','skill'],env,p/'work',timeout=45)
    if agent=='goose':run('discovery-goose-skill',PROGRAMS[agent]+['skills','list'],env,p/'work',timeout=20)
    result=run('discovery-'+agent,argv+['Summarize which project rules and skills are available. Do not invoke any tools.'],env,p/'work',timeout=65)
    events=capture(p);serialized=json.dumps(events)
    record={'agent':agent,'exit_code':result['exit_code'],'project_rule_in_request':marker in serialized,'skill_description_in_request':description in serialized,'skill_body_in_request':body in serialized,'request_count':len(events),'tool_schemas':[t for e in events for t in e['body'].get('tools',[]) if 'skill' in t.get('function',{}).get('name','').lower()]}
    write(ROOT/'evidence'/('discovery-'+agent+'-result.json'),json.dumps(record,indent=2))
    print('DISCOVERY_RESULT',json.dumps(record))
