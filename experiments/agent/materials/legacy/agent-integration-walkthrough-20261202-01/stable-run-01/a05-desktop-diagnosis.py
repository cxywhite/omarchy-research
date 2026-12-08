import pathlib,subprocess,json,os
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
for args in [["hyprctl","--help"],["hyprctl","version"],["hyprctl","activeworkspace","-j"]]:
    p=subprocess.run(args,capture_output=True,text=True,timeout=10)
    print("$ "+" ".join(args)+"\n"+p.stdout+"\nSTDERR\n"+p.stderr+"\nEXIT_CODE "+str(p.returncode))
for name in ["opencode-native","goose-adapted"]:
    case=root/name
    print("CASE_STATE",name,"default_exists",(case/"home/.config/omarchy/defaults/agent").exists(),"launches",[p.name for p in (case/"launches").iterdir()])
print("PROVIDER_STATE",(root/"provider-state.json").read_text())
print("PROVIDER_LOG",(root/"provider-process.log").read_text())
paths=subprocess.check_output(["pacman","-Ql","omarchy"],text=True).splitlines()
for line in paths:
    if any(x in line for x in ["workspace","menu.json","menu.toml","menu.yaml","menu-setup","setup-agent"]):print("PACKAGE_PATH",line)
path=pathlib.Path("/usr/bin/omarchy-menu")
print("MENU_EXECUTABLE",str(path.resolve()),"size",path.stat().st_size)
if path.is_file() and path.stat().st_size<12000:print(path.read_text())
