import pathlib,sys,json
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(ROOT))
from lab import write,env_for,run
from mock_provider import MockProvider,KEY
python=str(ROOT/'packages/python/bin/python3.12')
p,env=env_for('aider-configured');env['PYTHONPATH']=str(ROOT/'packages/aider/site-packages')
base=[python,'-B','-m','aider','--no-git','--no-auto-commits','--no-analytics','--no-check-update','--no-show-release-notes','--no-fancy-input','--no-pretty','--map-tokens','0','--edit-format','ask','--model','openai/gpt-4o','--timeout','15']
run('aider-no-auth',base+['--message','Reply only OMARCHY_PROTOCOL_OK.'],env,p/'work',timeout=45,stdin='n\n')
with MockProvider() as provider:
    for key in ['HTTP_PROXY','HTTPS_PROXY','http_proxy','https_proxy']:env[key]=provider.url
    run('aider-local-protocol',base+['--openai-api-key',KEY,'--openai-api-base',provider.url+'/v1','--message','Reply only OMARCHY_PROTOCOL_OK. Do not modify files.'],env,p/'work',timeout=45,stdin='n\n')
    print('MODEL_ENDPOINT_EVENTS',json.dumps(provider.events,indent=2))
    write(ROOT/'evidence/aider-protocol-events.json',json.dumps(provider.events,indent=2))
print('FIRST_RUN_FILES',[str(f.relative_to(p)) for f in p.rglob('*') if f.is_file()])
