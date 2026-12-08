import pathlib,sys,json,subprocess,time,shlex
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
sys.path.insert(0,str(root))
from lab import write_new
case=root/"goose-adapted"
for folder in (case/"launches").iterdir():
    rec=json.loads((folder/"launch.json").read_text())
    if rec["argv"][1:]==["session"]:
        log=(folder/"terminal.log").read_text(errors="replace")
        assert 'COMMAND_EXIT_CODE="0"' in log
        print("DEFAULT_SESSION_EXIT",log[-450:])
env=json.loads((case/"environment.json").read_text())
prompt="OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."
args=[str(root/"adapted-bin/omarchy-agent"),"--prompt",prompt]
phase=root/"desktop-run"
print("$ "+shlex.join(args))
with (phase/"goose-prompt.stdout").open("x") as stdout,(phase/"goose-prompt.stderr").open("x") as stderr:
    p=subprocess.Popen(args,cwd=case/"work",env=env,stdout=stdout,stderr=stderr,start_new_session=True)
write_new(phase/"goose-prompt-process.json",json.dumps({"pid":p.pid,"command":args,"started":time.time()},indent=2))
time.sleep(7)
print("START_STATUS",p.poll())
for folder in (case/"launches").iterdir():
    rec=json.loads((folder/"launch.json").read_text())
    if rec["argv"][1:2]==["run"]:
        print("LAUNCH_RECORD",json.dumps(rec))
        data=(folder/"terminal.log").read_text(errors="replace")
        print("TERMINAL_OUTPUT",data)
print("PROVIDER_EVENTS",(root/"provider-events.jsonl").read_text())
for filename in ["/home/test-user/.config/xdg-terminals.list","/home/test-user/.config/omarchy/defaults/terminal"]:
    path=pathlib.Path(filename)
    print("TERMINAL_SELECTION",filename,path.read_text() if path.is_file() else "absent")
path=pathlib.Path("/usr/share/applications/foot.desktop")
if path.is_file():
    print("FOOT_DESKTOP_ENTRY","\n".join(line for line in path.read_text().splitlines() if line.startswith(("Exec=","X-Terminal","X-AppId"))))
