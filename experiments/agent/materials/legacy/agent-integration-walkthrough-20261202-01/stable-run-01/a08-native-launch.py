import pathlib,sys,json,subprocess,time,os,hashlib
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
sys.path.insert(0,str(root))
from lab import run,write_new
for path,digest in json.loads((root/"before-hashes.json").read_text()).items():assert hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()==digest
clients=json.loads(subprocess.check_output(["hyprctl","clients","-j"],text=True))
assert not any(c.get("workspace",{}).get("id")==12 for c in clients),"Workspace 12 is occupied"
p=subprocess.run(["hyprctl","eval","hl.dispatch(hl.dsp.focus({workspace=12}))"],capture_output=True,text=True)
print("$ hyprctl eval 'hl.dispatch(hl.dsp.focus({workspace=12}))'\n"+p.stdout+"\n"+p.stderr+"\nEXIT_CODE "+str(p.returncode))
assert p.returncode==0
print("ACTIVE_WORKSPACE",subprocess.check_output(["hyprctl","activeworkspace","-j"],text=True))
for label,agent,command in [("opencode-native","opencode","/usr/bin/omarchy-default-agent"),("goose-adapted","goose",str(root/"adapted-bin/omarchy-default-agent"))]:
    case=root/label;env=json.loads((case/"environment.json").read_text())
    assert not (case/"home/.config/omarchy/defaults/agent").exists(),"Default already selected; do not repeat"
    r=run([command,agent],env,case/"work",timeout=25)
    write_new(case/"native-default-launch.json",json.dumps(r,indent=2))
    assert r["exit_code"]==0
    chosen=(case/"home/.config/omarchy/defaults/agent").read_text().strip()
    print("DEFAULT_SELECTION",label,chosen)
    assert chosen==agent
    time.sleep(4)
now=json.loads(subprocess.check_output(["hyprctl","clients","-j"],text=True))
before={c["address"] for c in json.loads((root/"desktop-before.json").read_text())["clients"]}
new=[{k:c.get(k) for k in ["address","class","initialClass","title","pid","workspace","at","size"]} for c in now if c["address"] not in before]
print("NEW_WINDOWS",json.dumps(new))
write_new(root/"native-agent-windows.json",json.dumps(new,indent=2))
for label in ["opencode-native","goose-adapted"]:
    for folder in (root/label/"launches").iterdir():
        print("LAUNCH_RECORD",label,(folder/"launch.json").read_text())
        print("TERMINAL_LOG",label,(folder/"terminal.log").read_text(errors="replace"))
