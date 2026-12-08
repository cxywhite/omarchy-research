import pathlib, os, json, subprocess, time, shlex, signal, hashlib
ROOT = pathlib.Path('/tmp/omarchy-agent-integration-supplement-20261202-01')
PREVIOUS = pathlib.Path('/tmp/omarchy-agent-onboarding-from-zero-20261202-01')
FIRST = pathlib.Path('/tmp/omarchy-agent-integration-20261202-01')
PROGRAMS = {
    'cline': [str(PREVIOUS/'packages/cline/bin/cline')],
    'aider': [str(PREVIOUS/'packages/python/bin/python3.12'), '-B', '-m', 'aider'],
    'mini': [str(PREVIOUS/'packages/python/bin/python3.12'), '-B', '-m', 'minisweagent.run.mini'],
    'opencode': [str(FIRST/'portable/opencode/opencode')],
    'goose': [str(FIRST/'portable/goose/goose')],
}

def write(path, data, mode=0o644):
    path = pathlib.Path(path)
    assert path.is_relative_to(ROOT)
    if isinstance(data, str): data = data.encode()
    fd = os.open(path, os.O_CREAT|os.O_EXCL|os.O_WRONLY, mode)
    with os.fdopen(fd, 'wb') as output: output.write(data)
    assert path.read_bytes() == data

def case(name, agent=None):
    assert name.replace('-', '').replace('_','').isalnum()
    p = ROOT/'cases'/name
    p.mkdir()
    safe = ['DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','DBUS_SESSION_BUS_ADDRESS','HYPRLAND_INSTANCE_SIGNATURE','XDG_SESSION_TYPE','TERM','COLORTERM']
    env = {k: os.environ[k] for k in safe if k in os.environ}
    dirs = {'HOME':p/'home','XDG_CONFIG_HOME':p/'home/.config','XDG_CACHE_HOME':p/'cache','XDG_DATA_HOME':p/'data','XDG_STATE_HOME':p/'state','TMPDIR':p/'tmp','MISE_DATA_DIR':p/'mise-data','MISE_CACHE_DIR':p/'mise-cache','MISE_CONFIG_DIR':p/'mise-config'}
    for d in dirs.values(): d.mkdir(parents=True,exist_ok=True)
    (p/'home/.local/bin').mkdir(parents=True)
    (p/'work').mkdir()
    env.update({k:str(v) for k,v in dirs.items()})
    env.update({'PATH':str(ROOT/'bin')+':'+str(p/'home/.local/bin')+':/usr/bin:/bin','LANG':'C.UTF-8','NO_COLOR':'1','PYTHONDONTWRITEBYTECODE':'1','DISABLE_TELEMETRY':'1','DO_NOT_TRACK':'1','HTTP_PROXY':'http://127.0.0.1:9','HTTPS_PROXY':'http://127.0.0.1:9','http_proxy':'http://127.0.0.1:9','https_proxy':'http://127.0.0.1:9','NO_PROXY':'127.0.0.1,localhost','no_proxy':'127.0.0.1,localhost','LITELLM_LOCAL_MODEL_COST_MAP':'True','MISE_OFFLINE':'1','OMARCHY_PATH':'/usr/share/omarchy','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','OPENCODE_DISABLE_AUTOUPDATE':'true','OPENCODE_DISABLE_DEFAULT_PLUGINS':'true'})
    if agent in ['aider','mini']: env['PYTHONPATH']=str(PREVIOUS/'packages'/agent/'site-packages')
    write(p/'environment.json',json.dumps(env,indent=2))
    return p,env

def run(label,args,env,cwd,timeout=45,stdin=''):
    cwd=pathlib.Path(cwd)
    assert cwd.is_relative_to(ROOT)
    print('$ '+shlex.join([str(a) for a in args]),flush=True)
    start=time.monotonic()
    proc=subprocess.Popen(args,env=env,cwd=cwd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
    timed_out=False
    try: stdout,stderr=proc.communicate(stdin,timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out=True
        assert os.getpgid(proc.pid)==proc.pid
        os.killpg(proc.pid,signal.SIGTERM)
        try: stdout,stderr=proc.communicate(timeout=8)
        except subprocess.TimeoutExpired: raise RuntimeError('Owned test did not exit after SIGTERM; inspect before proceeding')
    record={'command':list(args),'cwd':str(cwd),'exit_code':proc.returncode,'stdout':stdout,'stderr':stderr,'elapsed_seconds':round(time.monotonic()-start,3),'timed_out':timed_out}
    write(ROOT/'evidence'/(label+'.json'),json.dumps(record,ensure_ascii=False,indent=2))
    print('STDOUT:\n'+stdout+'\nSTDERR:\n'+stderr+'\nEXIT_CODE: '+str(proc.returncode)+'\nSECONDS: '+str(record['elapsed_seconds']),flush=True)
    return record
