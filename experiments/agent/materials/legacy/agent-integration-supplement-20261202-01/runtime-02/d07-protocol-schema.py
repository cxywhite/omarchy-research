import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup import *
e=json.loads((ROOT/'cases/mcp-first-cline/requests.json').read_text())[0]
print('COMPLETION_SCHEMA',json.dumps(next(t for t in e['body']['tools'] if t['function']['name']=='submit_and_exit')))
for agent in ['opencode','goose','cline']:
    p=ROOT/'cases'/('discovery-'+agent)
    ev=json.loads((p/'requests.json').read_text())
    locations=[]
    for request in ev:
        body=request['body']
        for i,message in enumerate(body.get('messages',[])):
            content=json.dumps(message)
            if 'lab-omarchy-supplement' in content:locations.append({'message':i,'role':message.get('role'),'snippet':content[max(0,content.find('lab-omarchy-supplement')-140):content.find('lab-omarchy-supplement')+600]})
    print('SKILL_LOCATIONS',agent,json.dumps(locations))
owned=[]
for proc in pathlib.Path('/proc').iterdir():
    if not proc.name.isdigit():continue
    try:
        cmd=(proc/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
        if str(ROOT) in cmd:owned.append({'pid':int(proc.name),'command':cmd})
    except (FileNotFoundError,PermissionError,ProcessLookupError):pass
print('OWNED_PROCESSES',json.dumps(owned))
