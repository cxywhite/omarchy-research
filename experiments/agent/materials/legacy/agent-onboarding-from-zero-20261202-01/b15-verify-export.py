import pathlib,sys,json,hashlib,subprocess,urllib.request,time,os,zipfile,io,base64
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(ROOT))
from lab import write,run
from desktop_test import context
results=json.loads((ROOT/'evidence/integration-results.json').read_text())
assert all(r['passed'] for r in results)
p,env,state=context('mini')
version=run('final-omarchy-version',['pacman','-Q','omarchy'],env,p/'work')
checks={}
for name in ['omarchy-agent','omarchy-default-agent','omarchy-launch-tui']:
    before=hashlib.sha256((ROOT/'originals'/name).read_bytes()).hexdigest()
    after=hashlib.sha256((pathlib.Path('/usr/bin')/name).read_bytes()).hexdigest()
    checks[name]={'before':before,'after':after,'unchanged':before==after}
default=hashlib.sha256(pathlib.Path('/home/test-user/.config/omarchy/defaults/agent').read_bytes()).hexdigest()
checks['real-default-agent']={'before':'b2d076433612c2ee7f40d95fcfaf3747b79b23b7303860b4c9435f20fe3490da','after':default,'unchanged':default=='b2d076433612c2ee7f40d95fcfaf3747b79b23b7303860b4c9435f20fe3490da'}
assert all(v['unchanged'] for v in checks.values())
assert version['stdout'].strip()=='omarchy 4.5.0-3'
windows=run('final-desktop-clients',['hyprctl','clients','-j'],env,p/'work')
addresses={w['address'] for w in json.loads(windows['stdout'])}
assert set(state['baseline_addresses'])==addresses
ready=json.loads((ROOT/'evidence/provider-ready.json').read_text())
cmd=(pathlib.Path('/proc')/str(ready['pid'])/'cmdline').read_bytes()
assert str(ROOT/'provider_service.py').encode() in cmd
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open(ready['url']+'/__events',timeout=5) as r:events=json.load(r)
write(ROOT/'evidence/provider-events-at-stop.json',json.dumps(events,indent=2))
with opener.open(ready['url']+'/__stop',timeout=5) as r:print('OWNED_PROVIDER_SHUTDOWN',r.read().decode())
for _ in range(30):
    try:done,status=os.waitpid(ready['pid'],os.WNOHANG)
    except ChildProcessError:done=ready['pid']
    if done:break
    time.sleep(.1)
remaining=[]
for proc in pathlib.Path('/proc').iterdir():
    if not proc.name.isdigit():continue
    try:
        cmd=(proc/'cmdline').read_bytes()
        if str(ROOT).encode() in cmd:remaining.append({'pid':int(proc.name),'command':cmd.replace(b'\0',b' ').decode(errors='replace')})
    except (OSError,PermissionError):pass
integrity={'version':version['stdout'].strip(),'checks':checks,'baseline_window_count':len(state['baseline_addresses']),'final_window_count':len(addresses),'original_windows_preserved':set(state['baseline_addresses'])==addresses,'remaining_test_processes':remaining,'all_integration_cases_passed':True}
write(ROOT/'evidence/final-integrity.json',json.dumps(integrity,indent=2))
print('FINAL_INTEGRITY',json.dumps(integrity,indent=2))
assert not remaining, 'Owned experiment process still running; inspect before closing channel'
selected={}
for folder in ['originals','adapted-bin','evidence']:
    for f in (ROOT/folder).rglob('*'):
        if f.is_file() and not f.is_symlink():selected[str(f.relative_to(ROOT))]=f
for f in ROOT.glob('*.py'):selected[f.name]=f
for f in (ROOT/'cases').rglob('*'):
    if not f.is_file() or f.is_symlink():continue
    rel=f.relative_to(ROOT)
    if 'caches' in rel.parts or 'cache' in rel.parts or 'sessions' in rel.parts or 'db' in rel.parts:continue
    if f.suffix in ['.json','.jsonl','.log','.yaml','.yml','.md','.history'] or f.name in ['.env','cline','aider','mini','agent']:
        selected[str(rel)]=f
for label,file in {
    'mini-local.py':'packages/mini/site-packages/minisweagent/environments/local.py',
    'mini-interactive.py':'packages/mini/site-packages/minisweagent/agents/interactive.py',
    'mini-config.py':'packages/mini/site-packages/minisweagent/run/utilities/config.py',
    'aider-models.py':'packages/aider/site-packages/aider/models.py',
}.items():selected['upstream-source/'+label]=ROOT/file
manifest=[];buffer=io.BytesIO()
with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
    for name,file in sorted(selected.items()):
        data=file.read_bytes()
        manifest.append({'path':name.replace('\\','/'),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        archive.writestr(name.replace('\\','/'),data)
    archive.writestr('export-manifest.json',json.dumps(manifest,indent=2))
data=buffer.getvalue()
assert len(data)<5*1024*1024
print('EXPORT_FILE_COUNT',len(manifest))
print('EXPORT_SHA256',hashlib.sha256(data).hexdigest())
print('EXPORT_BYTES',len(data))
print('EXPORT_BASE64',base64.b64encode(data).decode())
