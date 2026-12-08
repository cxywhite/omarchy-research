import pathlib,subprocess,sys,shutil,hashlib,json,platform,os
root=pathlib.Path("/tmp/omarchy-agent-onboarding-20261202-01")
print("NEW_FIXTURE_EXISTS",root.exists())
print("$ pacman -Q omarchy")
p=subprocess.run(["pacman","-Q","omarchy"],capture_output=True,text=True)
print(p.stdout,p.stderr,"EXIT_CODE",p.returncode)
print("RUNTIME",json.dumps({"python":sys.version,"executable":sys.executable,"machine":platform.machine(),"tmp_free_bytes":shutil.disk_usage("/tmp").free}))
for name in ["omarchy-default-agent","omarchy-agent","omarchy-launch-tui"]:
    path=pathlib.Path("/usr/bin")/name
    text=path.read_text()
    print("SYSTEM_SOURCE",name,"SHA256",hashlib.sha256(path.read_bytes()).hexdigest())
    if name=="omarchy-default-agent":
        print("DECLARED_AGENTS",next(s for s in text.splitlines() if s.startswith("# omarchy:args=")))
        print("CANDIDATE_NAME_MATCHES",json.dumps({k:bool(__import__("re").search(r"^"+__import__("re").escape(k)+r"(?:\s*\||\))",text,__import__("re").M)) for k in ["cline","aider","mini","mini-swe-agent"]}))
for name in ["cline","aider","mini","python3.12","python3.13","uv","node"]:
    print("PATH_LOOKUP",name,shutil.which(name))
for folder in [pathlib.Path("/home/test-user/.local/share/mise/installs/python")]:
    if folder.is_dir():print("PYTHON_INSTALL_DIRS",[p.name for p in folder.iterdir() if p.is_dir()])
p=pathlib.Path("/home/test-user/.config/omarchy/defaults/agent")
print("REAL_DEFAULT_SHA256",hashlib.sha256(p.read_bytes()).hexdigest())
