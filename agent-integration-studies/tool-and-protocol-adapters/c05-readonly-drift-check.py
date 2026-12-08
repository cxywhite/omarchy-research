import pathlib,subprocess,json,os,time
roots=[pathlib.Path('/tmp/omarchy-agent-onboarding-from-zero-20261202-01'),pathlib.Path('/tmp/omarchy-agent-integration-20261202-01'),pathlib.Path('/tmp/omarchy-agent-integration-supplement-20261202-01')]
for root in roots:
 print('ROOT',str(root),'exists',root.exists())
 if root.exists():
  print('ROOT_STAT',root.stat())
  for p in root.iterdir():
   print('CHILD',p.name,'exists',p.exists(),'dir',p.is_dir(),'symlink',p.is_symlink())
   if p.name in ['packages','portable'] and p.is_dir():
    for d in p.iterdir():
     print('PACKAGE_CHILD',str(d),'exists',d.exists(),'symlink',d.is_symlink())
     if d.is_dir():print('CONTENTS',[(f.name,f.is_symlink(),f.stat().st_size if f.exists() else None) for f in d.iterdir()])
for args in [['/usr/bin/findmnt','-T','/tmp'],['/usr/bin/journalctl','-u','systemd-tmpfiles-clean.service','--since','2 hours ago','--no-pager','-n','30']]:
 print('$',args)
 p=subprocess.run(args,capture_output=True,text=True,timeout=10);print('EXIT',p.returncode,'OUT',p.stdout,'ERR',p.stderr)
print('OWNED_PROCESS_SCAN')
for p in pathlib.Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:
  cwd=(p/'cwd').resolve()
  if any(cwd.is_relative_to(root) for root in roots):print('OWNED_PROCESS',p.name,str(cwd),(p/'comm').read_text().strip())
 except OSError:pass
