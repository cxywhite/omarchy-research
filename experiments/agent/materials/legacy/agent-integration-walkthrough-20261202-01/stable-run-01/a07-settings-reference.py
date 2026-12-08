import pathlib,subprocess,json
for package in ["omarchy-settings","hyprland"]:
    p=subprocess.run(["pacman","-Ql",package],capture_output=True,text=True)
    paths=[line.split(" ",1)[1].strip() for line in p.stdout.splitlines()]
    selected=[x for x in paths if x.endswith((".lua",".jsonc")) and any(k in x for k in ["hypr","menu","bind","agent"])]
    print("PACKAGE_CONFIG_PATHS",package,json.dumps(selected[:50]))
    shown=0
    for item in selected:
        path=pathlib.Path(item)
        if not path.is_file() or path.stat().st_size>300000:continue
        lines=path.read_text(errors="replace").splitlines()
        for i,line in enumerate(lines):
            if ("workspace" in line and any(k in line for k in ["hl.","dispatch","dispatcher"])) or "setup.default.agent" in line:
                print("CONFIG_REFERENCE",item,i+1,"\n"+"\n".join(lines[max(0,i-1):i+3]))
                shown+=1
                if shown>=15:break
        if shown>=15:break
p=subprocess.run(["hyprctl","dispatch","--help"],capture_output=True,text=True)
print("DISPATCH_HELP\n"+p.stdout+"\n"+p.stderr)
