import hashlib,json,os,pathlib,shlex,shutil,subprocess,time
def run(argv):
    print("$ "+shlex.join(argv))
    p=subprocess.run(argv,capture_output=True,text=True,timeout=8)
    print(p.stdout,end="");print(p.stderr,end="");print("EXIT_CODE:",p.returncode)
run(["pacman","-Qo","/usr/share/omarchy/bin/omarchy-agent"])
run(["pacman","-Q","bubblewrap"])
for path in [pathlib.Path("/etc/os-release"),pathlib.Path("/usr/share/omarchy/version"),pathlib.Path("/usr/share/omarchy/bin/omarchy-cmd-missing")]:
    if path.is_file():
        print("PUBLIC_RUNTIME_FILE",str(path));print(path.read_text())
tracked=[pathlib.Path("/usr/share/omarchy/bin/omarchy-agent"),pathlib.Path("/usr/share/omarchy/bin/omarchy-default-agent"),pathlib.Path("/usr/share/omarchy/bin/omarchy-launch-tui"),pathlib.Path.home()/".config/omarchy/defaults/agent"]
for path in tracked:
    print("BASELINE_SHA256",str(path),hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "ABSENT")
for path in [pathlib.Path.home()/".local/bin/opencode",pathlib.Path.home()/".local/share/mise/installs/opencode",pathlib.Path.home()/".local/share/mise/installs/python"]:
    print("CANDIDATE",str(path),"exists",path.exists(),"symlink",path.is_symlink())
    if path.is_dir():print("VERSIONS",[p.name for p in path.iterdir()][:12])
    elif path.is_symlink():print("TARGET",os.readlink(path))
print("CONTROLLED_DISPLAY_ENV",{key:os.environ.get(key) for key in ["WAYLAND_DISPLAY","XDG_RUNTIME_DIR","DISPLAY","DBUS_SESSION_BUS_ADDRESS"]})
