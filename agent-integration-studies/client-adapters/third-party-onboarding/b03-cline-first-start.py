import sys,json,pathlib
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(ROOT))
from lab import env_for,run
p,env=env_for('cline-no-auth')
exe=str(ROOT/'packages/cline/bin/cline')
run('cline-auth-help',[exe,'auth','--help'],env,p/'work')
run('cline-no-auth',[exe,'--json','--plan','--timeout','15','Reply only OMARCHY_PROTOCOL_OK. Do not call tools.'],env,p/'work',timeout=30)
run('cline-config-default',[exe,'config','--json'],env,p/'work')
for name in ['cline','aider','mini']:
    q,e=env_for(name+'-original-rejection')
    run(name+'-original-rejection',['/usr/bin/omarchy-default-agent',name],e,q/'work')
for name in ['omarchy-agent','omarchy-default-agent','omarchy-launch-tui']:
    print('SOURCE_BEGIN',name);print((ROOT/'originals'/name).read_text());print('SOURCE_END',name)
