import pathlib,os,json,subprocess,time,shlex
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
def write(path,data,mode=0o644):
    if isinstance(data,str):data=data.encode()
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,mode)
    with os.fdopen(fd,'wb') as f:f.write(data)
    assert path.read_bytes()==data
def env_for(name):
    p=ROOT/'cases'/name
    p.mkdir()
    keys={'DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','DBUS_SESSION_BUS_ADDRESS','HYPRLAND_INSTANCE_SIGNATURE','XDG_SESSION_TYPE','TERM','COLORTERM'}
    env={k:v for k,v in os.environ.items() if k in keys}
    dirs={'HOME':p/'home','XDG_CONFIG_HOME':p/'home/.config','XDG_CACHE_HOME':p/'cache','XDG_DATA_HOME':p/'data','XDG_STATE_HOME':p/'state','TMPDIR':p/'tmp','MISE_DATA_DIR':p/'mise-data','MISE_CACHE_DIR':p/'mise-cache','MISE_CONFIG_DIR':p/'mise-config'}
    for d in dirs.values():d.mkdir(parents=True,exist_ok=True)
    (p/'home/.local/bin').mkdir(parents=True)
    (p/'work').mkdir()
    env.update({k:str(v) for k,v in dirs.items()})
    env.update({'PATH':str(p/'home/.local/bin')+':/usr/bin:/bin','LANG':'C.UTF-8','NO_COLOR':'1','PYTHONDONTWRITEBYTECODE':'1','DISABLE_TELEMETRY':'1','DO_NOT_TRACK':'1','HTTP_PROXY':'http://127.0.0.1:9','HTTPS_PROXY':'http://127.0.0.1:9','http_proxy':'http://127.0.0.1:9','https_proxy':'http://127.0.0.1:9','NO_PROXY':'127.0.0.1,localhost','no_proxy':'127.0.0.1,localhost','LITELLM_LOCAL_MODEL_COST_MAP':'True'})
    write(p/'environment.json',json.dumps(env,indent=2))
    return p,env
def run(label,args,env,cwd,timeout=45,stdin=None):
    print('$ '+shlex.join(args),flush=True)
    started=time.monotonic()
    try:
        r=subprocess.run(args,env=env,cwd=cwd,input=stdin,capture_output=True,text=True,timeout=timeout)
        record={'command':args,'cwd':str(cwd),'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    except subprocess.TimeoutExpired as e:
        record={'command':args,'cwd':str(cwd),'exit_code':None,'timeout':timeout,'stdout':(e.stdout or b'').decode(errors='replace'),'stderr':(e.stderr or b'').decode(errors='replace')}
    record['elapsed_seconds']=round(time.monotonic()-started,3)
    write(ROOT/'evidence'/(label+'.json'),json.dumps(record,indent=2))
    print('STDOUT:\n'+record['stdout']+'\nSTDERR:\n'+record['stderr']+'\nEXIT_CODE: '+str(record['exit_code'])+'\nSECONDS: '+str(record['elapsed_seconds']),flush=True)
    return record
