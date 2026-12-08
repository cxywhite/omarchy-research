import pathlib,sys,json,subprocess,time,shlex
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
sys.path.insert(0,str(root))
from lab import write_new
phase=root/"desktop-run";phase.mkdir()
launches=[]
prompt="OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."
for label,args in [("opencode-prompt",["/usr/bin/omarchy-agent","--prompt",prompt]),("goose-default",[str(root/"adapted-bin/omarchy-default-agent"),"goose"])]:
    case=root/("opencode-native" if label.startswith("opencode") else "goose-adapted")
    if label=="goose-default":assert not (case/"home/.config/omarchy/defaults/agent").exists()
    env=json.loads((case/"environment.json").read_text())
    print("$ "+shlex.join(args))
    with (phase/(label+".stdout")).open("x") as stdout,(phase/(label+".stderr")).open("x") as stderr:
        p=subprocess.Popen(args,cwd=case/"work",env=env,stdout=stdout,stderr=stderr,start_new_session=True)
    launches.append({"label":label,"command":args,"pid":p.pid,"started":time.time()})
    time.sleep(4)
    print("START_STATUS",label,"pid",p.pid,"poll",p.poll())
    print("DEFAULT",label,(case/"home/.config/omarchy/defaults/agent").read_text().strip())
write_new(phase/"processes.json",json.dumps(launches,indent=2))
time.sleep(3)
before={c["address"] for c in json.loads((root/"desktop-before.json").read_text())["clients"]}
clients=json.loads(subprocess.check_output(["hyprctl","clients","-j"],text=True))
new=[{k:c.get(k) for k in ["address","class","pid","title","workspace","at","size"]} for c in clients if c["address"] not in before]
write_new(phase/"windows.json",json.dumps(new,indent=2))
print("NEW_WINDOWS",json.dumps(new))
for label in ["opencode-native","goose-adapted"]:
    for folder in (root/label/"launches").iterdir():print("LAUNCH_RECORD",label,(folder/"launch.json").read_text())
