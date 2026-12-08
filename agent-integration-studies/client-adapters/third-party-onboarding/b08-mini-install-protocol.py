import pathlib,sys,json,hashlib
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(ROOT))
from lab import write,env_for,run
from wheel_install import install_wheels
raw=fetch_artifact('mini')
assert hashlib.sha256(raw).hexdigest()=='fe5fd1930d95aa94de13afc58f1a939982bd471f68be78e518e1bb698351374b'
site=install_wheels('mini',raw)
python=str(ROOT/'packages/python/bin/python3.12')
base=[python,'-B','-m','minisweagent.run.mini']
p,env=env_for('mini-first-run');env['PYTHONPATH']=str(site)
run('mini-help',base+['--help'],env,p/'work',timeout=60)
run('mini-first-wizard',base+['--task','Run the isolated protocol fixture.','--exit-immediately'],env,p/'work',timeout=30,stdin='')
p,env=env_for('mini-configured');env['PYTHONPATH']=str(site)
globaldir=p/'home/.config/mini-swe-agent';globaldir.mkdir()
write(globaldir/'.env','MSWEA_CONFIGURED=true\nMSWEA_MODEL_NAME=openai/gpt-4o-mini\nOPENAI_API_KEY=synthetic-fixture-not-a-real-key\n')
url=json.loads((ROOT/'evidence/provider-ready.json').read_text())['url']
for key in ['HTTP_PROXY','HTTPS_PROXY','http_proxy','https_proxy']:env[key]=url
config='''agent:
  mode: yolo
  step_limit: 3
  cost_limit: 0
model:
  model_class: litellm
  model_name: openai/gpt-4o-mini
  cost_tracking: ignore_errors
  model_kwargs:
    api_base: URL/v1
    api_key: synthetic-fixture-not-a-real-key
    timeout: 10
environment:
  cwd: WORK
'''.replace('URL',url).replace('WORK',str(p/'work'))
write(p/'fixture-config.yaml',config)
print('MANUAL_GLOBAL_CONFIG',str(globaldir/'.env'));print((globaldir/'.env').read_text())
print('MODEL_AND_ACTION_CONFIG');print(config)
run('mini-local-protocol',base+['-c','mini.yaml','-c',str(p/'fixture-config.yaml'),'--task','Print OMARCHY_PROTOCOL_OK, then finish the isolated task.','--exit-immediately','--output',str(p/'first-task.traj.json')],env,p/'work',timeout=60,stdin='')
if (p/'first-task.traj.json').exists():
    traj=json.loads((p/'first-task.traj.json').read_text())
    print('TRAJECTORY_INFO',json.dumps(traj.get('info'),indent=2))
    print('TRAJECTORY_MESSAGES',json.dumps(traj.get('messages'),indent=2))
