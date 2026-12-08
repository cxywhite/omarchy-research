import pathlib,subprocess,json,os,base64,hashlib
root=pathlib.Path('/home/test-user/agent-tests/dsh-os-attribution-20261201-01')
om=pathlib.Path('/usr/share/omarchy')
r={'sources':{},'skills':{},'skill_locations':{},'package':{},'dsh_package':{},'crash_service':{}}
for name in ['omarchy-launch-tui','omarchy-cmd-missing','omarchy-notification-send','omarchy-notification-wait']:
 p=om/'bin'/name
 if p.is_file():r['sources'][str(p)]=p.read_text()[:24000]
p=subprocess.run([str(om/'bin'/'omarchy-default-agent')],capture_output=True,text=True,timeout=8)
r['default_agent']={'rc':p.returncode,'name':p.stdout.strip()}
p=subprocess.run(['pacman','-Qo',str(om/'bin'/'omarchy-agent')],capture_output=True,text=True,timeout=10)
r['package_owner']={'rc':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}
skills=om/'default'/'agents'/'skills'
if skills.is_dir():
 r['skill_names']=sorted(p.name for p in skills.iterdir() if p.is_dir())
 for d in skills.iterdir():
  p=d/'SKILL.md'
  if p.is_file() and p.stat().st_size<=35000:r['skills'][str(p)]=p.read_text()
for name in ['.agents/skills','.dsh/skills','.claude/skills','.codex/skills','.config/opencode/skills']:
 p=pathlib.Path('/home/test-user')/name
 r['skill_locations'][str(p)]={'exists':p.is_dir()}
 if p.is_dir():
  r['skill_locations'][str(p)]['matches']=[{'name:x':x.name,'symlink':x.is_symlink(),'target':str(x.resolve())} for x in p.iterdir() if x.name in r.get('skill_names',[])]
package=pathlib.Path('/home/test-user/.local/share/mise/installs/npm-deepseek-ai-dsh/0.2.2-rc.5/lib/node_modules/@deepseek-ai/dsh')
other=pathlib.Path('/home/test-user/.local/share/mise/installs/npm-deepseek-ai-dsh/0.2.2-rc.5/node_modules/@deepseek-ai/dsh')
if not package.is_dir():package=other
r['dsh_package']['path']=str(package)
if package.is_dir():
 r['dsh_package']['top_files']=sorted(p.name for p in package.iterdir())
 p=package/'package.json'
 if p.is_file():
  data=json.loads(p.read_text());r['dsh_package']['metadata']={k:data.get(k) for k in ['name','version','main','bin','type']}
 for name in ['dist','src','lib']:
  p=package/name
  if p.is_dir():r['dsh_package'][name]=sorted(x.name for x in p.iterdir())[:80]
dsh=pathlib.Path('/home/test-user/.local/share/mise/installs/npm-deepseek-ai-dsh/0.2.2-rc.5/node_modules/.bin/dsh')
r['dsh_binary']={'resolved':str(dsh.resolve())}
with dsh.open('rb') as f:r['dsh_binary']['header']=f.read(1800).decode('utf-8',errors='replace')
p=subprocess.run(['systemctl','--user','show','omarchy-crash-watch.service','--property=FragmentPath,ActiveState,SubState,Restart,Type,MainPID,ExecStart'],capture_output=True,text=True,timeout=10)
r['crash_service']['properties']=p.stdout.splitlines()
for line in p.stdout.splitlines():
 if line.startswith('FragmentPath='):
  unit=pathlib.Path(line.split('=',1)[1])
  if unit.is_file():r['crash_service']['unit_source']='\n'.join(x for x in unit.read_text().splitlines() if not x.startswith('Environment'))
data=json.dumps(r,ensure_ascii=False,indent=2).encode();p=root/'evidence'/'source-audit.json'
with p.open('xb') as f:f.write(data)
assert p.read_bytes()==data
print('SOURCE_SUMMARY '+json.dumps({k:v for k,v in r.items() if k not in ['sources','skills']},ensure_ascii=False),flush=True)
print('ARTIFACT '+json.dumps({'name':'source-audit.json','base64':base64.b64encode(data).decode(),'sha256':hashlib.sha256(data).hexdigest()}),flush=True)
