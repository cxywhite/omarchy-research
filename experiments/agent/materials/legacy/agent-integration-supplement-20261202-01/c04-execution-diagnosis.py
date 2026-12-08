import pathlib,os,sys,subprocess,json
R=pathlib.Path('/tmp/omarchy-agent-integration-supplement-20261202-01')
P=pathlib.Path('/tmp/omarchy-agent-onboarding-from-zero-20261202-01/packages/cline/bin/cline')
for p in [P,R/'cases/capability-help/work',pathlib.Path('/lib64/ld-linux-x86-64.so.2'),pathlib.Path('/usr/bin/bash')]:
 print('PATH',str(p),'exists',p.exists(),'symlink',p.is_symlink())
 if p.exists():print('STAT',p.stat())
 if p==P and p.exists():
  with p.open('rb') as f:print('MAGIC',f.read(128).hex())
for args in [['/usr/bin/true'],['/usr/bin/file',str(P)],['/usr/bin/readelf','-l',str(P)]]:
 print('$',args)
 try:
  q=subprocess.run(args,capture_output=True,text=True,timeout=10,cwd=R);print('EXIT',q.returncode,'OUT',q.stdout,'ERR',q.stderr)
 except Exception as e:print(type(e).__name__,str(e))
print('LAB_SOURCE\n'+(R/'lab.py').read_text())
