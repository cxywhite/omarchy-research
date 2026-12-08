import pathlib,os,json,subprocess,time,shlex
ROOT=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
def write_new(path,data):
    with path.open("x",encoding="utf-8") as f:f.write(data)
    assert path.read_text()==data
def case_env(name):
    assert name.replace("-","").isalnum()
    p=ROOT/name
    p.mkdir()
    keep={"DISPLAY","WAYLAND_DISPLAY","XDG_RUNTIME_DIR","DBUS_SESSION_BUS_ADDRESS","HYPRLAND_INSTANCE_SIGNATURE","XDG_SESSION_TYPE","TERM","COLORTERM"}
    env={k:v for k,v in os.environ.items() if k in keep}
    dirs={"HOME":p/"home","XDG_CONFIG_HOME":p/"home/.config","XDG_CACHE_HOME":p/"cache","XDG_DATA_HOME":p/"data","XDG_STATE_HOME":p/"state","TMPDIR":p/"tmp","MISE_DATA_DIR":p/"mise-data","MISE_CACHE_DIR":p/"mise-cache","MISE_CONFIG_DIR":p/"mise-config","GOOSE_CONFIG_DIR":p/"goose-config"}
    for path in dirs.values():path.mkdir(parents=True,exist_ok=True)
    (p/"home/.local/bin").mkdir(parents=True)
    (p/"work").mkdir()
    env.update({k:str(v) for k,v in dirs.items()})
    env.update({"PATH":str(p/"home/.local/bin")+":/usr/bin:/bin","LANG":"C.UTF-8","NO_COLOR":"1","PYTHONDONTWRITEBYTECODE":"1","DISABLE_TELEMETRY":"1","OPENCODE_DISABLE_AUTOUPDATE":"true","OPENCODE_DISABLE_MODELS_FETCH":"true","OPENCODE_DISABLE_DEFAULT_PLUGINS":"true","OPENCODE_DISABLE_PROJECT_CONFIG":"true","OPENCODE_DISABLE_CLAUDE_CODE":"true","GOOSE_DISABLE_KEYRING":"1"})
    return p,env
def run(args,env,cwd,timeout=30):
    print("$ "+shlex.join(args),flush=True)
    start=time.monotonic()
    try:
        r=subprocess.run(args,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout)
        out={"command":args,"cwd":str(cwd),"exit_code":r.returncode,"stdout":r.stdout,"stderr":r.stderr}
    except subprocess.TimeoutExpired as e:
        out={"command":args,"cwd":str(cwd),"exit_code":None,"timeout":timeout,"stdout":(e.stdout or b"").decode(errors="replace"),"stderr":(e.stderr or b"").decode(errors="replace")}
    out["elapsed_seconds"]=round(time.monotonic()-start,3)
    print("STDOUT:\n"+out["stdout"]+"\nSTDERR:\n"+out["stderr"]+"\nEXIT_CODE: "+str(out["exit_code"])+"\nELAPSED_SECONDS: "+str(out["elapsed_seconds"]),flush=True)
    return out
