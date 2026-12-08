import pathlib,sys,os,subprocess,hashlib,json,shutil
R=pathlib.Path('/tmp/omarchy-agent-integration-supplement-20261202-01')
print('NEW_ROOT_EXISTS',R.exists())
p=subprocess.run(['/usr/bin/pacman','-Q','omarchy'],capture_output=True,text=True)
print('$ pacman -Q omarchy\n'+p.stdout+'STDERR '+p.stderr+'EXIT '+str(p.returncode))
print('SYSTEM_PYTHON',sys.version)
for root in ['/tmp/omarchy-agent-onboarding-20261202-01','/tmp/omarchy-agent-integration-walkthrough-20261202-01','/tmp/omarchy-agent-integration-20261202-01']:
 p=pathlib.Path(root);print('OLD_ROOT',root,p.exists())
 if p.exists():
  print('ROOT_CHILDREN',[x.name for x in p.iterdir()])
  for f in p.rglob('*'):
   if f.is_file() and f.name in ['opencode','goose','cline','python3.12'] and '/site-packages/' not in str(f):print('CANDIDATE_BINARY',str(f),f.stat().st_size)
print('SAFE_SESSION_ENV',json.dumps({k:os.environ[k] for k in ['WAYLAND_DISPLAY','XDG_RUNTIME_DIR','DBUS_SESSION_BUS_ADDRESS','HYPRLAND_INSTANCE_SIGNATURE','DISPLAY','TERM','OMARCHY_PATH'] if k in os.environ}))
for p in sorted(pathlib.Path('/usr/bin').glob('omarchy-*')):
 if any(s in p.name for s in ['agent','skill','crash','diagnos','menu']): print('SYSTEM_COMPONENT',p.name,p.stat().st_size)
for name in ['omarchy-agent','omarchy-default-agent','omarchy-launch-tui','omarchy-agent-prompt']:
 p=pathlib.Path('/usr/bin')/name
 if p.exists(): print('SOURCE',name,'SHA256',hashlib.sha256(p.read_bytes()).hexdigest(),'\n'+p.read_text())
print('PACKAGE_ASSET_PATHS')
p=subprocess.run(['/usr/bin/pacman','-Ql','omarchy'],capture_output=True,text=True)
for line in p.stdout.splitlines():
 if any(t in line for t in ['skill','agents','AGENTS','instruction','crash','diagnos','menu']):print(line)
