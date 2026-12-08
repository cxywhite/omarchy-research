import pathlib,os,json,subprocess,shutil,hashlib,base64,re
parent=pathlib.Path('/home/test-user/agent-tests')
root=parent/'dsh-os-attribution-20261201-01'
if not parent.is_dir() or parent.is_symlink() or root.exists():raise RuntimeError('Unexpected experiment location')
root.mkdir();ev=root/'evidence';ev.mkdir()
om=pathlib.Path(os.environ.get('OMARCHY_PATH','/home/test-user/.local/share/omarchy'))
result={'uid':os.getuid(),'cwd':os.getcwd(),'omarchy_path':str(om),'sources':{},'files':{},'services':{},'instructions':{}}
for p in [pathlib.Path('/home/test-user/AGENTS.md'),parent/'AGENTS.md']:
 if p.is_file():result['instructions'][str(p)]=p.read_text()[:30000]
version=om/'version'
if version.is_file():result['version']=version.read_text().strip()
b=om/'bin'
if b.is_dir():
 names=sorted(p.name for p in b.iterdir() if p.is_file() and any(s in p.name for s in ['-ai','agent','crash','skill','debug']))
 result['candidate_commands']=names
 for name in names:
  p=b/name
  if p.stat().st_size<=25000:result['sources'][str(p)]=p.read_text(errors='replace')
for dirname in ['skills','default/agents','default/claude','default/codex','default/opencode','default/hypr','config','applications']:
 p=om/dirname
 if p.is_dir():result['files'][str(p)]=sorted(x.name for x in p.iterdir())[:90]
for name in ['dsh','omarchy-launch-ai','omarchy-launch-terminal','omarchy-menu']:
 result.setdefault('executables',{})[name]=shutil.which(name)
for name in ['dsh-web.service','dsh-relay.service']:
 p=subprocess.run(['systemctl','--user','show',name,'--property=FragmentPath,ActiveState,SubState,Restart,Type,MainPID'],capture_output=True,text=True,timeout=10)
 result['services'][name]={'rc':p.returncode,'properties':p.stdout.splitlines()}
p=subprocess.run(['systemctl','--user','list-unit-files','--no-legend','--no-pager'],capture_output=True,text=True,timeout=10)
result['relevant_user_units']=[l for l in p.stdout.splitlines() if re.search(r'omarchy|dsh|crash|agent',l,re.I)]
p=subprocess.run(['systemctl','list-unit-files','--no-legend','--no-pager'],capture_output=True,text=True,timeout=10)
result['relevant_system_units']=[l for l in p.stdout.splitlines() if re.search(r'omarchy|dsh|crash|agent',l,re.I)]
p=ev/'inventory.json'
data=json.dumps(result,ensure_ascii=False,indent=2).encode()
with p.open('xb') as f:f.write(data)
assert p.read_bytes()==data
print('INVENTORY_SUMMARY '+json.dumps({k:v for k,v in result.items() if k not in ['sources','instructions']},ensure_ascii=False),flush=True)
print('ARTIFACT '+json.dumps({'name':'inventory.json','base64':base64.b64encode(data).decode(),'sha256':hashlib.sha256(data).hexdigest()}),flush=True)
