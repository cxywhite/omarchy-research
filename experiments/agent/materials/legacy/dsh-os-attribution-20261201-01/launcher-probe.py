import pathlib,os,subprocess,json,hashlib,base64
root=pathlib.Path('/home/test-user/agent-tests/dsh-os-attribution-20261201-01')
probe=root/'launcher-probes';probe.mkdir();bins=probe/'bin';bins.mkdir();workspace=probe/'workspace';workspace.mkdir()
om=pathlib.Path('/usr/share/omarchy')
baseline=json.loads((root/'evidence/session-summary.json').read_text())['baseline_hashes']
for path,meta in baseline.items():
 p=pathlib.Path(path)
 if hashlib.sha256(p.read_bytes()).hexdigest()!=meta['sha256']:raise RuntimeError('Installed source or service changed; stop')
stub="""#!/usr/bin/python3
import os,sys,json,pathlib
name=pathlib.Path(sys.argv[0]).name
r={'name':name,'argv':sys.argv[1:],'cwd':os.getcwd()}
if name=='wl-copy':r['stdin']=sys.stdin.read()
fd=os.open(os.environ['ATTRIBUTION_CAPTURE'],os.O_WRONLY|os.O_APPEND)
try:os.write(fd,(json.dumps(r,ensure_ascii=False)+'\\n').encode())
finally:os.close(fd)
if name=='journalctl':
 sys.stdout.write(pathlib.Path(os.environ['ATTRIBUTION_JOURNAL']).read_text())
elif name=='coredumpctl':
 print('2026-12-01 10:30:00 +0800 812340 1000 1000 SIGSEGV present /test-fixtures/fixture-viewer')
elif name=='omarchy-toggle-enabled':
 sys.exit(0 if sys.argv[1:]==['crash-ignore/fixture-muted'] else 1)
elif name=='omarchy-i18n':
 print(' '.join(sys.argv[1:]))
elif name=='busctl':
 print('u 999001')
elif name=='dsh':
 print('Unexpected real-agent dispatch blocked by recorder',file=sys.stderr);sys.exit(97)
"""
for name in ['wl-copy','omarchy-launch-tui','omarchy-notification-wait','journalctl','coredumpctl','omarchy-toggle-enabled','omarchy-i18n','busctl','dsh']:
 p=bins/name;fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o700)
 with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(stub)
 assert p.read_text()==stub
with (workspace/'fixture.txt').open('x') as f:f.write('Synthetic context marker: OSATTR-CONTEXT-01\n')
results=[]
def run(name,args,cwd,extra=None):
 capture=probe/(name+'.jsonl')
 with capture.open('x') as f:pass
 env=dict(os.environ);env['PATH']=str(bins)+':'+env['PATH'];env['ATTRIBUTION_CAPTURE']=str(capture)
 if extra:env.update(extra)
 p=subprocess.run(args,cwd=cwd,env=env,capture_output=True,text=True,timeout=20)
 events=[json.loads(l) for l in capture.read_text().splitlines() if l]
 r={'name':name,'rc':p.returncode,'stdout':p.stdout[:2000],'stderr':p.stderr[:2000],'events':events};results.append(r);return r
prompt='Read fixture.txt only. Report OSATTR-CONTEXT-01 and the working directory.\nQuoted data: \"two words\"; this is task text.'
a=run('workspace-entry',[str(om/'bin/omarchy-agent-prompt'),prompt],workspace)
b=run('home-entry',[str(om/'bin/omarchy-agent-prompt'),prompt],pathlib.Path('/home/test-user'))
c=run('crash-entry',[str(om/'bin/omarchy-agent-crash'),'812340','fixture-viewer','/test-fixtures/fixture-viewer','SIGSEGV'],workspace)
events=[
{'_UID':str(os.getuid()),'COREDUMP_COMM':'fixture-viewer','COREDUMP_PID':'812340','COREDUMP_EXE':'/test-fixtures/fixture-viewer','COREDUMP_SIGNAL_NAME':'SIGSEGV'},
{'_UID':str(os.getuid()),'COREDUMP_COMM':'fixture-viewer','COREDUMP_PID':'812341','COREDUMP_EXE':'/test-fixtures/fixture-viewer','COREDUMP_SIGNAL_NAME':'SIGSEGV'},
{'_UID':str(os.getuid()+1),'COREDUMP_COMM':'other-user','COREDUMP_PID':'812342','COREDUMP_EXE':'/test-fixtures/other-user','COREDUMP_SIGNAL_NAME':'SIGSEGV'},
{'_UID':str(os.getuid()),'COREDUMP_COMM':'bad-pid','COREDUMP_PID':'not-a-pid','COREDUMP_EXE':'/test-fixtures/bad-pid','COREDUMP_SIGNAL_NAME':'SIGSEGV'},
{'_UID':str(os.getuid()),'COREDUMP_COMM':'internal','COREDUMP_PID':'812343','COREDUMP_EXE':'/test-fixtures/omarchy-agent-fixture','COREDUMP_SIGNAL_NAME':'SIGSEGV'},
{'_UID':str(os.getuid()),'COREDUMP_COMM':'muted','COREDUMP_PID':'812344','COREDUMP_EXE':'/test-fixtures/fixture-muted','COREDUMP_SIGNAL_NAME':'SIGSEGV'},
{'_UID':str(os.getuid()),'COREDUMP_COMM':'fixture second; text','COREDUMP_PID':'812345','COREDUMP_EXE':'/test-fixtures/fixture-second','COREDUMP_SIGNAL_NAME':'SIGABRT'}]
journal=probe/'synthetic-journal.jsonl'
with journal.open('x') as f:
 for e in events:f.write(json.dumps(e)+'\n')
d=run('crash-watcher',[str(om/'bin/omarchy-crash-watch')],workspace,{'ATTRIBUTION_JOURNAL':str(journal)})
def tagged(r,n):return [e for e in r['events'] if e['name']==n]
def click_args(e):
 args=e['argv']
 i=args.index('omarchy-exec-argv')
 return json.loads(args[i+2])
workspace_launch=tagged(a,'omarchy-launch-tui')
home_launch=tagged(b,'omarchy-launch-tui')
clip=tagged(a,'wl-copy')
crash_clip=tagged(c,'wl-copy')
bus=tagged(d,'busctl')
clicks=[click_args(e) for e in bus]
checks={
'workspace_entry_exit_zero':a['rc']==0,
'prompt_preserved_in_clipboard_payload':len(clip)==1 and clip[0]['stdin']==prompt,
'workspace_directory_preserved':len(workspace_launch)==1 and workspace_launch[0]['cwd']==str(workspace),
'captures_full_access_web_command_without_running_it':len(workspace_launch)==1 and workspace_launch[0]['argv']==['--app-id=org.omarchy.agent','env','DSH_PERMISSION_MODE=danger-full-access','dsh','web'],
'prompt_not_passed_as_agent_argument':len(workspace_launch)==1 and prompt not in workspace_launch[0]['argv'],
'home_launch_uses_work_directory':len(home_launch)==1 and home_launch[0]['cwd']==('/home/test-user/Work' if pathlib.Path('/home/test-user/Work').is_dir() else '/home/test-user'),
'crash_prompt_contains_pid_signal_and_skill':len(crash_clip)==1 and all(x in crash_clip[0]['stdin'] for x in ['812340','SIGSEGV','/test-fixtures/fixture-viewer','/usr/share/omarchy/default/agents/skills/diagnose-crash/SKILL.md']),
'watcher_two_notifications_from_seven_synthetic_events':len(clicks)==2,
'watcher_click_args_correct':clicks==[['omarchy-agent-crash','812340','fixture-viewer','/test-fixtures/fixture-viewer','SIGSEGV'],['omarchy-agent-crash','812345','fixture second; text','/test-fixtures/fixture-second','SIGABRT']],
'no_real_agent_dispatch':not any(e['name']=='dsh' for r in results for e in r['events']),
'installed_source_hashes_unchanged':all(hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()==v['sha256'] for p,v in baseline.items())
}
pkg=pathlib.Path('/home/test-user/.local/share/mise/installs/npm-deepseek-ai-dsh/0.2.2-rc.5/node_modules/@deepseek-ai/dsh')
docs={}
for name in ['skills','sandbox','permission-presets','persistence','session','system-prompt']:
 p=pkg/'docs/subsystems'/(name+'.md')
 if p.is_file():docs[name]=p.read_text()
report={'method':'Unmodified installed launch/watch scripts; record-only clipboard, terminal and D-Bus adapters; synthetic journal/core metadata. No real crash, notification or full-access agent was launched.','cases':results,'checks':checks,'dsh_references':docs}
data=json.dumps(report,ensure_ascii=False,indent=2).encode();p=root/'evidence/launcher-probe.json'
with p.open('xb') as f:f.write(data)
assert p.read_bytes()==data
print('LAUNCHER_RESULT '+json.dumps(checks),flush=True)
print('ARTIFACT '+json.dumps({'name':'launcher-probe.json','base64':base64.b64encode(data).decode(),'sha256':hashlib.sha256(data).hexdigest()}),flush=True)
