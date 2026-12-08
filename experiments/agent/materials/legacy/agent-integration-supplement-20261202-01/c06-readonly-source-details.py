import pathlib,subprocess
R=pathlib.Path('/tmp/omarchy-agent-integration-supplement-20261202-01')
for name in ['/usr/bin/omarchy-provision-user','/tmp/omarchy-agent-integration-20261202-01/lab.py']:
 p=pathlib.Path(name)
 if p.exists():print('SOURCE',name,'\n'+p.read_text())
for args in [['/usr/bin/rg','-n','-e','setup.default.agent','-e','menu.json','/usr/share/omarchy/default','/usr/share/omarchy/shell/plugins/menu/Menu.qml']]:
 print('$',args);q=subprocess.run(args,capture_output=True,text=True,timeout=10,cwd=R);print(q.stdout,q.stderr,q.returncode)
for n in ['opencode-protocol','goose-protocol']:
 p=pathlib.Path('/tmp/omarchy-agent-integration-20261202-01')/n/'home/.config'
 if p.exists():
  for f in p.rglob('*'):
   if f.is_file() and f.suffix in ['.yaml','.json'] and f.stat().st_size<5000:print('PREVIOUS_ISOLATED_CONFIG',str(f),'\n'+f.read_text())
