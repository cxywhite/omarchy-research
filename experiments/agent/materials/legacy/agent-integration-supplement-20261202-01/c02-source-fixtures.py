import pathlib,sys,os,json,subprocess,hashlib
R=pathlib.Path('/tmp/omarchy-agent-integration-supplement-20261202-01')
assert not R.exists();R.mkdir()
for name in ['originals','evidence','cases','bin','shared','packages']:(R/name).mkdir()
def write(p,data,mode=0o644):
 if isinstance(data,str):data=data.encode()
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,mode)
 with os.fdopen(fd,'wb') as f:f.write(data)
 assert p.read_bytes()==data
names=['omarchy-agent','omarchy-default-agent','omarchy-agent-prompt','omarchy-agent-crash','omarchy-launch-tui','omarchy-launch-floating-terminal-with-presentation','omarchy-menu']
hashes={}
for name in names:
 p=pathlib.Path('/usr/bin')/name;data=p.read_bytes();write(R/'originals'/name,data,0o755);hashes[str(p)]=hashlib.sha256(data).hexdigest()
 if name in names[3:]:print('SOURCE',name,'\n'+data.decode())
default=pathlib.Path('/home/test-user/.config/omarchy/defaults/agent')
hashes[str(default)]=hashlib.sha256(default.read_bytes()).hexdigest()
write(R/'evidence/before-hashes.json',json.dumps(hashes,indent=2))
print('SYSTEM_ASSET_ROOT',[p.name for p in pathlib.Path('/usr/share/omarchy').iterdir()])
found=subprocess.run(['rg','-l','-e',r'\.agents/skills','-e','AGENTS.md','-e','skills/omarchy','/usr/share/omarchy'],capture_output=True,text=True)
print('RULE_REFERENCES\n'+found.stdout)
for path in found.stdout.splitlines():
 p=pathlib.Path(path)
 if p.stat().st_size<25000 and p.suffix in ['.sh','.md','.js','.json','.toml','.yaml']:print('RULE_SOURCE',path,'\n'+p.read_text())
for name in ['/usr/share/omarchy/shell/plugins/menu/MenuModel.js','/usr/share/omarchy/shell/plugins/agents/README.md']:
 p=pathlib.Path(name);print('ASSET_SOURCE',name,'\n'+p.read_text());write(R/'originals'/p.name,p.read_bytes())
print('QM_TOOLS')
import shutil
for name in ['qml','qml6','qmljs','qjs','qs','quickshell','node','mise','ollama']:
 print(name,shutil.which(name))
