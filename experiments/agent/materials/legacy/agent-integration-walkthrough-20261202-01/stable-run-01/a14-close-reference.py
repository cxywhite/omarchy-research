import pathlib,json,subprocess
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
path=pathlib.Path("/usr/share/omarchy/default/hypr/bindings/tiling.lua")
print("TILING_REFERENCE","\n".join(path.read_text().splitlines()[:30]))
meta=pathlib.Path("/usr/share/hypr/stubs/hl.meta.lua").read_text().splitlines()
shown=0
for i,line in enumerate(meta):
    if any(s in line.lower() for s in ["close(", "close =", "close fun", "close:"]):
        print("CLOSE_REFERENCE","\n".join(meta[max(0,i-8):i+6]))
        shown+=1
        if shown>=4:break
before={x["address"] for x in json.loads((root/"desktop-before.json").read_text())["clients"]}
clients=json.loads(subprocess.check_output(["hyprctl","clients","-j"],text=True))
print("REMAINING_WINDOWS",json.dumps([{k:x.get(k) for k in ["address","class","pid","workspace","title"]} for x in clients if x["address"] not in before]))
