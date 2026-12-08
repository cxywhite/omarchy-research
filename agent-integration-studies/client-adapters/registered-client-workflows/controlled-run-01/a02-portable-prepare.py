import pathlib,json,hashlib,subprocess,os,io,tarfile,shlex,time
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
assert not root.exists(), "Fixture already exists: inspect before proceeding"
root.mkdir()
for name in ["omarchy-agent","omarchy-default-agent","omarchy-launch-tui"]:
    path=pathlib.Path("/usr/bin")/name
    print("$ cat "+shlex.quote(str(path))+"\n"+path.read_text())
package=pathlib.Path("/home/test-user/.local/share/mise/installs/opencode/2.4.3/node_modules/@opencode/cli/package.json")
print("INSTALLED_METADATA_PATH",str(package),"exists",package.exists())
if package.is_file():
    obj=json.loads(package.read_text())
    print("INSTALLED_METADATA",json.dumps({k:obj.get(k) for k in ["name","version","bin","dependencies"]}))
    bins=obj.get("bin",{})
    if isinstance(bins,str):bins={"opencode":bins}
    for name,rel in bins.items():
        path=package.parent/rel
        print("INSTALLED_BIN",name,str(path),path.exists(),str(path.resolve()))
        if path.is_file():
            raw=path.read_bytes()
            print("INSTALLED_BIN_SIZE",len(raw),"SHA256",hashlib.sha256(raw).hexdigest())
            if len(raw)<12000 and raw[:2]==b"#!":print("INSTALLED_BIN_SCRIPT\n"+raw.decode())
for name,digest in [("opencode","99493c1b96d102faa5e3807c5f2e20f7f1dfc2e5915f0c03c37663adc308a5be"),("goose","a774667de6c20206a60d78d7bece2d9dda8389667e4f5c2fc8aaa758d1e81ef3")]:
    data=fetch_artifact(name)
    assert hashlib.sha256(data).hexdigest()==digest
    folder=root/"portable"/name
    folder.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as tf:
        members=tf.getmembers()
        print("ARCHIVE",name,[(m.name,m.size,m.type.decode()) for m in members])
        selected=[m for m in members if m.isfile() and pathlib.PurePosixPath(m.name).name==name]
        assert len(selected)==1
        target=folder/name
        incoming=tf.extractfile(selected[0]).read()
        with target.open("xb") as f:f.write(incoming)
        assert hashlib.sha256(target.read_bytes()).digest()==hashlib.sha256(incoming).digest()
        target.chmod(0o700)
    env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","HOME":str(folder/"home"),"XDG_CONFIG_HOME":str(folder/"config"),"XDG_DATA_HOME":str(folder/"data"),"XDG_CACHE_HOME":str(folder/"cache"),"XDG_STATE_HOME":str(folder/"state"),"NO_COLOR":"1","DISABLE_TELEMETRY":"1","OPENCODE_DISABLE_AUTOUPDATE":"true","OPENCODE_DISABLE_MODELS_FETCH":"true","OPENCODE_DISABLE_DEFAULT_PLUGINS":"true","OPENCODE_DISABLE_PROJECT_CONFIG":"true","OPENCODE_DISABLE_CLAUDE_CODE":"true"}
    for key in ["HOME","XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME","XDG_STATE_HOME"]:pathlib.Path(env[key]).mkdir()
    for args in [[str(target),"--version"],[str(target),"--help"]]+([[str(target),"run","--help"],[str(target),"session","--help"]] if name=="goose" else []):
        print("$ "+shlex.join(args))
        start=time.monotonic()
        try:
            result=subprocess.run(args,env=env,cwd=root,capture_output=True,text=True,timeout=25)
            print("STDOUT:\n"+result.stdout+"\nSTDERR:\n"+result.stderr+"\nEXIT_CODE: "+str(result.returncode))
        except subprocess.TimeoutExpired as e:
            print("TIMEOUT",e.stdout,e.stderr)
            raise
        print("ELAPSED_SECONDS",round(time.monotonic()-start,3))
