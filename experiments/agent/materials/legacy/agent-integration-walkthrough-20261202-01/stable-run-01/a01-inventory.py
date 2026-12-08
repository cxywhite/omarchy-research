import hashlib,json,pathlib,subprocess
print("STABLE_RUNTIME",subprocess.run(["pacman","-Q","omarchy"],capture_output=True,text=True).stdout.strip())
for name in ["omarchy-agent","omarchy-default-agent","omarchy-launch-tui"]:
    path=pathlib.Path("/usr/bin")/name
    print("SOURCE_SHA256",name,hashlib.sha256(path.read_bytes()).hexdigest())
root=pathlib.Path("/home/test-user/.local/share/mise/installs/opencode/2.4.3")
for path in [root/"package.json",root/"node_modules/opencode/package.json",root/"node_modules/opencode-ai/package.json"]:
    if path.is_file():
        obj=json.loads(path.read_text())
        print("INSTALLED_PACKAGE_METADATA",str(path),{key:obj.get(key) for key in ["name","version","bin","dependencies"]})
bin_dir=root/"node_modules/.bin"
if bin_dir.is_dir():
    for path in list(bin_dir.iterdir())[:15]:
        print("INSTALLED_BIN",path.name,str(path.resolve()))
print("FIXTURE_EXISTS",pathlib.Path("/tmp/omarchy-agent-integration-20261202-01").exists())
