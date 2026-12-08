import sys,tarfile,io,difflib
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
p,env=case('install-cline-from-empty','cline')
binpath=p/'bin';binpath.mkdir();env['PATH']=str(binpath)+':'+env['PATH']
origin=json.loads((ROOT/'evidence/provider-ready-v2.json').read_text())['url']
for k in ['HTTP_PROXY','HTTPS_PROXY','http_proxy','https_proxy']:env[k]=origin
baseurl=origin+'/case/'+p.name+'/baseline/v1'
write(p/'runtime.json',json.dumps({'environment':env,'baseurl':baseurl},indent=2))
original_default=(ROOT/'originals/omarchy-default-agent').read_text()
original_agent=(ROOT/'originals/omarchy-agent').read_text()
assert original_default.count('case "$1" in\n')==1
assert original_agent.count('case "$agent" in\n')==2
adapted_default=original_default.replace('case "$1" in\n','case "$1" in\ncline) agent="cline"; name="Cline"; agent_installer="lab-install-cline" ;;\n',1)
adapted_agent=original_agent.replace('case "$agent" in\n','case "$agent" in\ncline)\n  command=(cline)\n  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")\n  ;;\n',1)
for name,old,new in [('omarchy-default-agent',original_default,adapted_default),('omarchy-agent',original_agent,adapted_agent)]:
    write(binpath/name,new,0o755)
    patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='original/'+name,tofile='isolated/'+name))
    write(p/(name+'.patch'),patch)
    run('install-cline-syntax-'+name,['bash','-n',str(binpath/name)],env,p/'work')
wrapper='#!/usr/bin/python3\nimport os,sys\na=sys.argv[1:]\nif a and a[0]=="--":a=a[1:]\nif len(a)>1:raise SystemExit("Expected exactly one prompt")\nprompt=a[0] if a else "Reply only OMARCHY_SUPPLEMENT_OK. Do not call tools."\nexe='+repr(str(p/'packages/cline/bin/cline'))+'\nos.execv(exe,[exe,"--plan","--json","--timeout","25","--retries","1","--",prompt])\n'
installer='#!/usr/bin/python3\nimport sys\nsys.path.insert(0,'+repr(str(ROOT))+')\nfrom lab import *\nimport tarfile,io\nP=pathlib.Path('+repr(str(p))+')\nBASEURL='+repr(baseurl)+'\nWRAPPER='+repr(wrapper)+'\n'
installer+=r"""
assert sys.argv[1:] in [['--check'],['--now']]
receipt=P/'install-receipt.json';binary=P/'packages/cline/bin/cline';entry=P/'home/.local/bin/cline'
with (P/'installer-events.jsonl').open('a') as f:f.write(json.dumps({'argument':sys.argv[1],'time':time.time()})+'\n')
def complete():
    if not receipt.exists():return False
    data=json.loads(receipt.read_text())
    return binary.is_file() and entry.is_file() and hashlib.sha256(binary.read_bytes()).hexdigest()==data['binary_sha256'] and hashlib.sha256(entry.read_bytes()).hexdigest()==data['wrapper_sha256']
if sys.argv[1]=='--check':
    print('INSTALL_CHECK '+str(complete()));sys.exit(0 if complete() else 1)
if receipt.exists():
    assert complete();print('INSTALL_ALREADY_COMPLETE');sys.exit(0)
assert not binary.exists() and not entry.exists()
archive=ROOT/'artifacts/cline.tar.gz'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='b73a234182d54400a01b65a59b03f0b5ae58245914826ecf4656b4d775295438'
binary.parent.mkdir(parents=True)
with tarfile.open(archive,'r:gz') as tar:
    members=[m for m in tar.getmembers() if m.isfile() and pathlib.PurePosixPath(m.name).name=='cline']
    assert len(members)==1
    write(binary,tar.extractfile(members[0]).read(),0o755)
write(entry,WRAPPER,0o755)
args=[str(binary),'auth','--provider','openai','--apikey','synthetic-fixture-not-a-real-key','--modelid','gpt-4o','--baseurl',BASEURL]
print('$ '+shlex.join(args),flush=True)
auth=subprocess.run(args,text=True,capture_output=True,timeout=35)
print('AUTH_STDOUT\n'+auth.stdout+'\nAUTH_STDERR\n'+auth.stderr+'\nAUTH_EXIT '+str(auth.returncode),flush=True)
assert auth.returncode==0
version=subprocess.run([str(binary),'--version'],text=True,capture_output=True,timeout=20)
assert version.returncode==0
write(receipt,json.dumps({'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'wrapper_sha256':hashlib.sha256(entry.read_bytes()).hexdigest(),'version':version.stdout.strip(),'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest()},indent=2))
assert complete();print('INSTALL_COMPLETE '+version.stdout.strip(),flush=True)
"""
write(binpath/'lab-install-cline',installer,0o755)
write(p/'installer-events.jsonl','')
assert not (p/'home/.config/omarchy/defaults/agent').exists()
assert not (p/'home/.cline').exists()
initial=run('install-cline-initial-check',[str(binpath/'lab-install-cline'),'--check'],env,p/'work')
rejected=run('install-cline-original-rejection',[str(ROOT/'originals/omarchy-default-agent'),'cline'],env,p/'work')
empty=run('install-cline-empty-default',[str(binpath/'omarchy-default-agent')],env,p/'work')
install=run('install-cline-native-chain',[str(binpath/'omarchy-default-agent'),'--install','cline'],env,p/'work',timeout=85)
check=run('install-cline-final-check',[str(binpath/'lab-install-cline'),'--check'],env,p/'work')
def fingerprint():
    return {str(f.relative_to(p)):{'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'mtime_ns':f.stat().st_mtime_ns} for f in [p/'packages/cline/bin/cline',p/'home/.local/bin/cline',p/'install-receipt.json',p/'home/.config/omarchy/defaults/agent']}
before=fingerprint()
repeat=run('install-cline-repeat',[str(binpath/'lab-install-cline'),'--now'],env,p/'work')
after=fingerprint()
extdir=p/'home/.config/omarchy/extensions';extdir.mkdir()
checked='[[ "$(omarchy-default-agent)" == "cline" ]]'
extension={'setup.default.agent.cline':{'label':'Cline','aliases':['lab-cline'],'action':'omarchy-default-agent cline','checked':checked}}
write(extdir/'omarchy-menu.jsonc',json.dumps(extension,indent=2))
menu=run('install-cline-menu-checked',['bash','-c',checked],env,p/'work')
readdefault=run('install-cline-read-default',[str(binpath/'omarchy-default-agent')],env,p/'work')
events=capture(p)
item={'initial_check_exit':initial['exit_code'],'native_unsupported_exit':rejected['exit_code'],'empty_default':empty['stdout'],'install_exit':install['exit_code'],'provider_marker':MARKER in install['stdout'],'final_check_exit':check['exit_code'],'repeat_exit':repeat['exit_code'],'repeat_preserved_hash_and_mtime':before==after,'default_agent':readdefault['stdout'].strip(),'menu_checked_exit':menu['exit_code'],'request_count':len(events),'receipt':json.loads((p/'install-receipt.json').read_text()),'installer_events':[json.loads(x) for x in (p/'installer-events.jsonl').read_text().splitlines()],'menu_extension':extension}
write(ROOT/'evidence/install-cline-result.json',json.dumps(item,indent=2));print('INSTALL_RESULT',json.dumps(item))
