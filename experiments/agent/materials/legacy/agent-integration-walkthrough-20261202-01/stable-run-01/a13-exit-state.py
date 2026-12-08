import pathlib,json,subprocess,re
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
before={x["address"] for x in json.loads((root/"desktop-before.json").read_text())["clients"]}
clients=json.loads(subprocess.check_output(["hyprctl","clients","-j"],text=True))
print("REMAINING_WINDOWS",json.dumps([{k:x.get(k) for k in ["address","class","pid","workspace","title"]} for x in clients if x["address"] not in before]))
for folder in (root/"opencode-native/launches").iterdir():
    rec=json.loads((folder/"launch.json").read_text())
    log=(folder/"terminal.log").read_text(errors="replace")
    print("LOG_STATE",rec["argv"],"bytes",len(log),"ended",'COMMAND_EXIT_CODE=' in log)
    cleaned=re.sub(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)","",log)
    cleaned=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",cleaned)
    print("LOG_TEXT_TAIL",re.sub(r"[ \t]+"," ",cleaned[-6000:]))
meta=pathlib.Path("/usr/share/hypr/stubs/hl.meta.lua")
lines=meta.read_text().splitlines()
for i,line in enumerate(lines):
    if "window.close" in line:
        print("CLOSE_API_REFERENCE","\n".join(lines[max(0,i-12):i+6]))
print("FAILED_PHASE_OUTPUTS_PRESENT",[(n,(root/n).exists()) for n in ["final-integrity.json","native-exits.json","replay-cli-tests.py"]])
