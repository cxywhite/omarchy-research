import json,pathlib,shlex,subprocess
def run(argv):
    print("$ "+shlex.join(argv))
    p=subprocess.run(argv,capture_output=True,text=True,timeout=12)
    print(p.stdout,end="");print(p.stderr,end="");print("EXIT_CODE:",p.returncode)
base=pathlib.Path("/usr/share/omarchy/bin")
names=sorted(p.name for p in base.iterdir() if p.name.startswith(("omarchy-update","omarchy-channel","omarchy-snapshot")))
print("AVAILABLE_UPDATE_HELPERS",names)
for name in ["omarchy-update","omarchy-channel","omarchy-channel-get","omarchy-channel-set","omarchy-update-system-pkgs","omarchy-update-pkg-prune","omarchy-update-requires-free-space","omarchy-update-restart"]:
    path=base/name
    if path.is_file():
        print("SOURCE_BEGIN",name);print(path.read_text());print("SOURCE_END",name)
run(["pacman-conf","--repo-list"])
run(["pacman-conf","--repo","omarchy","Server"])
run(["pacman","-Si","omarchy"])
run(["df","-h","/","/home"])
run(["findmnt","-no","SOURCE,FSTYPE,OPTIONS","/"])
