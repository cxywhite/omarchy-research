import pathlib,sys,json,shlex
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(ROOT))
from lab import write,env_for,run
url=json.loads((ROOT/'evidence/provider-ready.json').read_text())['url']
python=str(ROOT/'packages/python/bin/python3.12')
for name in ['cline','aider','mini']:
    p,env=env_for(name+'-integrated')
    env['PATH']=str(ROOT/'adapted-bin')+':'+env['PATH']
    for key in ['HTTP_PROXY','HTTPS_PROXY','http_proxy','https_proxy']:env[key]=url
    program=[str(ROOT/'packages/cline/bin/cline')] if name=='cline' else [python,'-B','-m','aider' if name=='aider' else 'minisweagent.run.mini']
    if name!='cline':env['PYTHONPATH']=str(ROOT/'packages'/name/'site-packages')
    wrapper='#!/bin/bash\nexec /usr/bin/python3 -B '+shlex.quote(str(ROOT/'run_agent.py'))+' '+shlex.quote(name+'-integrated')+' "$@"\n'
    write(p/'home/.local/bin'/name,wrapper,0o755)
    if name=='cline':
        run('cline-integrated-auth',program+['auth','--provider','openai','--apikey','synthetic-fixture-not-a-real-key','--modelid','gpt-4o','--baseurl',url+'/v1'],env,p/'work',timeout=45)
    elif name=='aider':
        config='''model: openai/gpt-4o
openai-api-key: synthetic-fixture-not-a-real-key
openai-api-base: URL/v1
edit-format: ask
git: false
auto-commits: false
analytics: false
check-update: false
show-release-notes: false
map-tokens: 0
timeout: 15
'''.replace('URL',url)
        write(p/'home/.aider.conf.yml',config)
        cache=p/'home/.aider/caches';cache.mkdir(parents=True)
        data=(ROOT/'packages/aider/site-packages/litellm/model_prices_and_context_window_backup.json').read_bytes()
        assert isinstance(json.loads(data),dict)
        write(cache/'model_prices_and_context_window.json',data)
        print('AIDER_LOCAL_MODEL_METADATA_SEEDED',len(data))
    else:
        conf=p/'home/.config/mini-swe-agent';conf.mkdir()
        write(conf/'.env','MSWEA_CONFIGURED=true\nMSWEA_MODEL_NAME=openai/gpt-4o-mini\nOPENAI_API_KEY=synthetic-fixture-not-a-real-key\n')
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
        program+=['-c','mini.yaml','-c',str(p/'fixture-config.yaml')]
    write(p/'runtime.json',json.dumps({'env':env,'program':program},indent=2))
    print('INTEGRATED_CASE_READY',name,'wrapper',wrapper,'program',program)
    run(name+'-wrapper-syntax',['bash','-n',str(p/'home/.local/bin'/name)],env,p/'work')
clients=run('desktop-baseline-clients',['hyprctl','clients','-j'],env,p/'work')
active=run('desktop-baseline-workspace',['hyprctl','activeworkspace','-j'],env,p/'work')
assert clients['exit_code']==0 and active['exit_code']==0
windows=json.loads(clients['stdout']);current=json.loads(active['stdout'])
used={w['workspace']['id'] for w in windows}
empty=next(w for w in [12,13,14,15,16] if w not in used)
write(ROOT/'evidence/desktop-state.json',json.dumps({'original_workspace':current['id'],'test_workspace':empty,'baseline_addresses':[w['address'] for w in windows]},indent=2))
print('DESKTOP_TEST_WORKSPACE',empty,'ORIGINAL_WORKSPACE',current['id'])
helper='''import pathlib,sys,json,subprocess,time,shlex
from lab import ROOT,write,run
def context(name):
    assert name in ['cline','aider','mini']
    p=ROOT/'cases'/(name+'-integrated')
    env=json.loads((p/'runtime.json').read_text())['env']
    state=json.loads((ROOT/'evidence/desktop-state.json').read_text())
    return p,env,state
def launch(name):
    p,env,state=context(name)
    assert not (p/'home/.config/omarchy/defaults/agent').exists()
    run(name+'-focus-workspace',['hyprctl','eval','hl.dispatch(hl.dsp.focus({workspace='+str(state['test_workspace'])+'}))'],env,p/'work')
    args=[str(ROOT/'adapted-bin/omarchy-default-agent'),name]
    print('$ '+shlex.join(args),flush=True)
    log=(p/'native-launch.log').open('x')
    process=subprocess.Popen(args,env=env,cwd=p/'work',stdout=log,stderr=log,start_new_session=True)
    time.sleep(14)
    result=run(name+'-desktop-clients',['hyprctl','clients','-j'],env,p/'work')
    windows=json.loads(result['stdout'])
    candidates=[]
    for w in windows:
        if w['address'] in state['baseline_addresses']:continue
        cmd=pathlib.Path('/proc')/str(w['pid'])/'cmdline'
        text=cmd.read_bytes().replace(b'\\0',b' ').decode(errors='replace') if cmd.exists() else ''
        if str(p/'home/.local/bin'/name) in text:candidates.append(dict(w,process_command=text))
    print('OWNED_WINDOWS',json.dumps(candidates,indent=2))
    write(p/'desktop-launch.json',json.dumps({'launcher_pid':process.pid,'launcher_exit_code':process.poll(),'windows':candidates},indent=2))
    run(name+'-read-default',[str(ROOT/'adapted-bin/omarchy-default-agent')],env,p/'work')
    print('LAUNCH_LOG', (p/'native-launch.log').read_text())
    assert len(candidates)==1, 'Expected one owned Agent terminal'
def close(name):
    p,env,state=context(name)
    own=json.loads((p/'desktop-launch.json').read_text())['windows'];assert len(own)==1
    address=own[0]['address']
    run(name+'-close-focus',['hyprctl','eval','hl.dispatch(hl.dsp.focus({workspace='+str(state['test_workspace'])+'}))'],env,p/'work')
    active=run(name+'-active-before-close',['hyprctl','activewindow','-j'],env,p/'work')
    window=json.loads(active['stdout']);assert window.get('address')==address and window['pid']==own[0]['pid']
    cmd=(pathlib.Path('/proc')/str(window['pid'])/'cmdline').read_bytes().replace(b'\\0',b' ').decode(errors='replace')
    assert str(p/'home/.local/bin'/name) in cmd
    run(name+'-native-close',['hyprctl','eval','hl.dispatch(hl.dsp.window.close())'],env,p/'work')
    time.sleep(2)
    result=run(name+'-clients-after-close',['hyprctl','clients','-j'],env,p/'work')
    assert address not in {w['address'] for w in json.loads(result['stdout'])}
    print('OWNED_WINDOW_CLOSED',name,address)
'''
compile(helper,'desktop_test.py','exec');write(ROOT/'desktop_test.py',helper)
