import pathlib,os,signal,time,json,sys
R=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(R))
from lab import write
old=json.loads((R/'evidence/final-integrity.json').read_text())
owned=old['remaining_test_processes']
assert len(owned)==1
pid=owned[0]['pid'];p=pathlib.Path('/proc')/str(pid)
if p.exists():
 cmd=(p/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
 assert cmd==owned[0]['command']
 assert '--cline-hub-daemon' in cmd and str(R/'cases/cline-no-auth/work') in cmd
 assert (p/'cwd').resolve()==R/'cases/cline-no-auth/work'
 print('OWNED_HUB_CONFIRMED',pid,cmd)
 print('$ kill -TERM',pid)
 os.kill(pid,signal.SIGTERM)
 for _ in range(50):
  if not p.exists() or not (p/'cmdline').read_bytes():break
  time.sleep(.1)
remaining=[]
for p in pathlib.Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:
  cmd=(p/'cmdline').read_bytes()
  if str(R).encode() in cmd:remaining.append({'pid':int(p.name),'command':cmd.replace(b'\0',b' ').decode(errors='replace')})
 except OSError:pass
print('REMAINING_OWNED_PROCESSES',json.dumps(remaining))
assert not remaining
old['remaining_test_processes']=remaining
old['hub_shutdown']={'pid':pid,'signal':'SIGTERM','exited':True}
write(R/'evidence/final-integrity-completed.json',json.dumps(old,indent=2))
print('FINAL_INTEGRITY_COMPLETED',json.dumps(old,indent=2))
