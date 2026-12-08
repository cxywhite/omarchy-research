import json, os, pathlib, shutil, subprocess, time
def run(argv,timeout=8):
    import shlex
    print("$ "+shlex.join(argv))
    start=time.monotonic()
    try:
        p=subprocess.run(argv,capture_output=True,text=True,timeout=timeout)
        print(p.stdout,end="")
        print(p.stderr,end="")
        print("EXIT_CODE:",p.returncode,"ELAPSED_SECONDS:",round(time.monotonic()-start,3))
    except subprocess.TimeoutExpired:
        print("TIMEOUT_SECONDS:",timeout)
print("SURVEY: read-only runtime and Agent inventory")
run(["uname","-srmo"])
run(["python3","--version"])
for name in ["bash","node","python3","git","opencode","aider","goose","omarchy-agent","omarchy-default-agent","omarchy-install-ai-cli","omarchy-launch-tui","gtk-launch","gio","hyprctl"]:
    print("COMMAND_PATH",name,shutil.which(name))
omarchy=pathlib.Path(os.environ.get("OMARCHY_PATH",str(pathlib.Path.home()/".local/share/omarchy")))
print("OMARCHY_PATH",omarchy)
if (omarchy/".git").exists():
    run(["git","-C",str(omarchy),"rev-parse","HEAD"])
for rel in ["bin/omarchy-agent","bin/omarchy-default-agent","bin/omarchy-install-ai-cli","bin/omarchy-launch-tui"]:
    path=omarchy/rel
    if path.is_file():
        print("SOURCE_BEGIN",rel)
        print(path.read_text())
        print("SOURCE_END",rel)
for folder in [pathlib.Path("/tmp"),pathlib.Path.home()/"agent-os-tests"]:
    if folder.is_dir():
        print("TEST_PATHS",str(folder),[p.name for p in folder.iterdir() if any(s in p.name.lower() for s in ["agent","compat","omarchy","opencode","portable"])][:45])
print("ISOLATED_TARGET_EXISTS",pathlib.Path("/tmp/omarchy-agent-integration-20261202-01").exists())
run(["hyprctl","activewindow","-j"])
