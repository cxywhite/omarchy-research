import pathlib,json,io,zipfile,base64,hashlib,subprocess
root=pathlib.Path("/tmp/omarchy-agent-integration-20261202-01")
files=[]
for name in ["before-hashes.json","final-integrity.json","native-exits.json","replay-validation.json","provider-state.json","provider-events.jsonl","provider-process.log","omarchy-default-agent.patch","omarchy-agent.patch","lab.py","mock_provider.py","replay-cli-tests.py","desktop-provider.py"]:
    files.append(root/name)
for folder in ["originals","adapted-bin","desktop-run"]:
    files.extend(p for p in (root/folder).iterdir() if p.is_file())
for label in ["opencode-protocol","goose-protocol"]:
    files.append(root/label/"result.json")
for name in ["default-rejected.json","launch-rejected.json"]:
    files.append(root/"goose-negative"/name)
for label,agent in [("opencode-native","opencode"),("goose-adapted","goose")]:
    case=root/label
    files.extend([case/"environment.json",case/"home/.local/bin"/agent,case/"home/.config/omarchy/defaults/agent"])
    if (case/"native-default-launch.json").is_file():files.append(case/"native-default-launch.json")
    for launch in (case/"launches").iterdir():
        files.extend([launch/"launch.json",launch/"terminal.log"])
validation=json.loads((root/"replay-validation.json").read_text())
line=next(s for s in validation["stdout"].splitlines() if s.startswith("REPLAY_SUMMARY "))
for entry in json.loads(line.removeprefix("REPLAY_SUMMARY ")):
    assert entry["passed"]
    path=pathlib.Path(entry["path"])
    assert root in path.resolve().parents
    files.append(path)
files=sorted(set(files))
manifest=[]
buffer=io.BytesIO()
with zipfile.ZipFile(buffer,"w",compression=zipfile.ZIP_DEFLATED) as z:
    for path in files:
        assert path.is_file() and not path.is_symlink()
        relative=path.relative_to(root).as_posix()
        data=path.read_bytes()
        manifest.append({"path":relative,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
        z.writestr(relative,data)
    z.writestr("evidence-manifest.json",json.dumps(manifest,indent=2))
data=buffer.getvalue()
print("EXPORT_META "+json.dumps({"archive_bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"file_count":len(manifest)+1}))
print("EXPORT_BASE64 "+base64.b64encode(data).decode())
print("FINAL_VERSION "+subprocess.check_output(["pacman","-Q","omarchy"],text=True).strip())
left=[]
for p in pathlib.Path("/proc").iterdir():
    if not p.name.isdigit():continue
    try:
        raw=(p/"cmdline").read_bytes()
        if str(root).encode() in raw:left.append(p.name)
    except (FileNotFoundError,PermissionError,ProcessLookupError):pass
print("REMAINING_OWNED_PROCESSES",json.dumps(left))
assert not left
