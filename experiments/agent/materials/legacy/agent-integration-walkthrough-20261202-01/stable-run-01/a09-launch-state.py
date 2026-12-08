import pathlib,json,subprocess
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
for label in ["opencode-native","goose-adapted"]:
    case=root/label
    default=case/"home/.config/omarchy/defaults/agent"
    print("DEFAULT_STATE",label,default.read_text() if default.exists() else "absent")
    for folder in (case/"launches").iterdir():
        print("LAUNCH_RECORD",label,(folder/"launch.json").read_text())
        data=(folder/"terminal.log").read_text(errors="replace")
        print("TERMINAL_LOG_LENGTH",len(data),"TAIL",data[-6500:])
before={x["address"] for x in json.loads((root/"desktop-before.json").read_text())["clients"]}
clients=json.loads(subprocess.check_output(["hyprctl","clients","-j"],text=True))
print("NEW_WINDOWS",json.dumps([{k:c.get(k) for k in ["address","class","pid","title","workspace","at","size"]} for c in clients if c["address"] not in before]))
for path in pathlib.Path("/proc").iterdir():
    if not path.name.isdigit():continue
    try:
        raw=(path/"cmdline").read_bytes()
        if str(root).encode() in raw:
            print("FIXTURE_PROCESS",path.name,raw.replace(b"\0",b" ").decode(errors="replace"))
    except (FileNotFoundError,PermissionError,ProcessLookupError):pass
print("PROVIDER_LOG",(root/"provider-process.log").read_text())
