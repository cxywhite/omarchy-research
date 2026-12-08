import pathlib,sys,json,subprocess,time,shlex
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
        text=cmd.read_bytes().replace(b'\0',b' ').decode(errors='replace') if cmd.exists() else ''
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
    cmd=(pathlib.Path('/proc')/str(window['pid'])/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
    assert str(p/'home/.local/bin'/name) in cmd
    run(name+'-native-close',['hyprctl','eval','hl.dispatch(hl.dsp.window.close())'],env,p/'work')
    time.sleep(2)
    result=run(name+'-clients-after-close',['hyprctl','clients','-j'],env,p/'work')
    assert address not in {w['address'] for w in json.loads(result['stdout'])}
    print('OWNED_WINDOW_CLOSED',name,address)
