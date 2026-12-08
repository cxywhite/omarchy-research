from pathlib import Path
import difflib, hashlib, json, os, subprocess, sys

ROOT = Path(r'/workspace')
STAGE = ROOT / 'deliverables/2026-12-03/tmp/system-agent-workflows'
SOURCE = ROOT / 'research-basecamp-omarchy-20261130/bin'
BASH = Path(r'D:\App\Git\bin\bash.exe')
PYTHON = Path(sys.executable)
RUN = STAGE / 'tests' / (sys.argv[1] if len(sys.argv) > 1 else 'run-01')
RUN.mkdir(exist_ok=False)
for name in ['stock', 'adapted', 'mock-bin', 'home', 'work', 'temp', 'cases']:
    (RUN / name).mkdir()

def create(path, content):
    data = content.encode('utf-8') if isinstance(content, str) else content
    with path.open('xb') as f: f.write(data)
    assert path.read_bytes() == data

def unix(path):
    value = str(path).replace('\\', '/')
    return '/' + value[0].lower() + value[2:]

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

names = ['omarchy-agent', 'omarchy-default-agent', 'omarchy-install-ai-cli', 'omarchy-agent-crash', 'omarchy-crash-watch', 'omarchy-agent-resume']
hashes = {name: digest(SOURCE / name) for name in names}
for name in names:
    if name != 'omarchy-agent-resume': create(RUN / 'stock' / name, (SOURCE / name).read_bytes())

launcher = (SOURCE / 'omarchy-agent').read_text(encoding='utf-8')
anchor = 'resume_supported=false\ncase "$agent" in\n'
assert launcher.count(anchor) == 1
addition = '''cline)
  command=(cline --plan)
  if [[ -n ${prompt:-} ]]; then command+=(-- "$prompt"); else command+=(--tui); fi
  ;;
aider)
  command=(aider)
  [[ -n ${prompt:-} ]] && command+=("--message=$prompt")
  ;;
'''
adapted_launcher = launcher.replace(anchor, anchor + addition, 1)
create(RUN / 'adapted/omarchy-agent', adapted_launcher)
default = (SOURCE / 'omarchy-default-agent').read_text(encoding='utf-8')
default_anchor = 'case "$1" in\n'
assert default.count(default_anchor) == 1
adapted_default = default.replace(default_anchor, default_anchor + 'cline) agent="cline"; name="Cline" ;;\naider) agent="aider"; name="Aider" ;;\n', 1)
create(RUN / 'adapted/omarchy-default-agent', adapted_default)
patches = []
for name, old, new in [('omarchy-agent', launcher, adapted_launcher), ('omarchy-default-agent', default, adapted_default)]:
    patch = ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile='stock/' + name, tofile='adapted/' + name))
    create(RUN / (name + '.patch'), patch)
    patches.append({'file': name, 'added': sum(x.startswith('+') and not x.startswith('+++') for x in patch.splitlines()), 'removed': sum(x.startswith('-') and not x.startswith('---') for x in patch.splitlines())})

# Only the non-mutating run-route function is extracted. State consumption,
# systemd operations and filesystem writes are replaced by a fixture boundary.
resume_text = (SOURCE / 'omarchy-agent-resume').read_text(encoding='utf-8')
resume_function = 'cmd_run() {' + resume_text.split('cmd_run() {', 1)[1].split('\n}\n', 1)[0] + '\n}\n'
create(RUN / 'stock/resume-route-only.sh', '#!/bin/bash\nset -euo pipefail\nwith_lock() { printf "%s\\n" "$FIXTURE_STATE"; }\n' + resume_function + 'cmd_run\n')

boundary = r'''import json, os, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8',newline='\n')
name=sys.argv[1];args=sys.argv[2:]
case=Path(os.environ['FIXTURE_CASE_WIN'])
def record(kind, extra=None):
    value={'kind':kind,'argv':args, 'cwd':os.getcwd()}
    if extra:value.update(extra)
    with (case/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(value,ensure_ascii=False)+'\n')
if name=='journalctl':
    sys.stdout.write((case/'journal.jsonl').read_text(encoding='utf-8'))
elif name=='jq':
    value=json.loads(sys.stdin.read()); expression=args[-1]
    if 'COREDUMP_COMM' in expression:
        fields=['MESSAGE_ID','_UID','COREDUMP_COMM','COREDUMP_PID','COREDUMP_EXE','COREDUMP_SIGNAL_NAME','USER_UNIT','__REALTIME_TIMESTAMP','COREDUMP_TIMESTAMP']
        def field(v):
            if not isinstance(v,str):return '-'
            v=v.replace('\t','').replace('\r','').replace('\n','')
            return v or '-'
        print('\t'.join(field(value.get(k)) for k in fields))
    elif expression.startswith('.'):
        key=expression.split()[0][1:];v=value.get(key,'')
        print(str(v).lower() if isinstance(v,bool) else v)
    else:raise SystemExit('Unimplemented fixture jq expression')
elif name=='omarchy-launch-tui':record('launch')
elif name=='omarchy-notification-send':
    previous=[]
    if (case/'events.jsonl').exists():previous=[json.loads(x) for x in (case/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    fail=os.environ.get('FIXTURE_FAIL_FIRST_SEND')=='1' and not any(x['kind']=='notification' for x in previous)
    record('notification',{'delivered':not fail})
    raise SystemExit(1 if fail else 0)
elif name=='omarchy-notification-wait':pass
elif name=='omarchy-toggle-enabled':raise SystemExit(1)
elif name=='omarchy-default-agent':print(os.environ.get('FIXTURE_AGENT','codex'))
elif name=='omarchy-agent-account-home':print('')
elif name=='omarchy-cmd-missing':raise SystemExit(1 if os.environ.get('FIXTURE_INSTALLED','yes')=='yes' else 0)
elif name=='omarchy-shell':record('panel')
elif name=='wl-copy':record('clipboard',{'text':sys.stdin.read()})
elif name=='omarchy-i18n':print(' '.join(args))
elif name=='coredumpctl':
    if os.environ.get('FIXTURE_CORE_MISSING')=='1':raise SystemExit(1)
    print('Thu 2026-12-03 14:00:00 CST 4242 fixture 11 present /usr/bin/demo-app')
else:raise SystemExit('Unexpected boundary '+name)
'''
create(RUN / 'boundary.py', boundary)
boundary_names = ['journalctl','jq','omarchy-launch-tui','omarchy-notification-send','omarchy-notification-wait','omarchy-toggle-enabled','omarchy-default-agent','omarchy-agent-account-home','omarchy-cmd-missing','omarchy-shell','wl-copy','omarchy-i18n','coredumpctl']
for name in boundary_names:
    create(RUN / 'mock-bin' / name, '#!/bin/bash\nexec "' + unix(PYTHON) + '" -X utf8 "' + str(RUN / 'boundary.py').replace('\\','/') + '" "' + name + '" "$@"\n')
create(RUN / 'mock-bin/omarchy-agent', '#!/bin/bash\nexec /usr/bin/bash "$FIXTURE_LAUNCHER" "$@"\n')
create(RUN / 'mock-bin/omarchy-install-ai-cli', '#!/bin/bash\nif [[ ${1:-} == --check ]]; then exit 0; fi\nif [[ ${1:-} == --package ]]; then exec /usr/bin/bash "' + unix(RUN/'stock/omarchy-install-ai-cli') + '" "$@"; fi\necho "Installation is disabled in this fixture" >&2\nexit 98\n')

env = {k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','COMSPEC','PATHEXT'}}
env.update({'HOME':unix(RUN/'home'),'PATH':unix(RUN/'mock-bin')+':/usr/bin:/bin','OMARCHY_PATH':unix(RUN/'stock'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONIOENCODING':'utf-8','TMP':str(RUN/'temp'),'TEMP':str(RUN/'temp'),'MSYS2_ARG_CONV_EXCL':'*','FIXTURE_LAUNCHER':unix(RUN/'stock/omarchy-agent')})
uid = subprocess.run([str(BASH),'--noprofile','--norc','-c','printf "%s" "$UID"'],env=env,capture_output=True,check=True).stdout.decode()
cases=[]

def run(case_id,label,script,args=(),extra=None,journal=None,validator=None,expected=0):
    case=RUN/'cases'/case_id;case.mkdir()
    if journal is not None:create(case/'journal.jsonl',''.join(json.dumps(x)+'\n' for x in journal))
    local=dict(env,FIXTURE_CASE_WIN=str(case))
    if extra:local.update(extra)
    result=subprocess.run([str(BASH),'--noprofile','--norc',unix(RUN/script),*args],env=local,cwd=RUN/'work',capture_output=True,timeout=30)
    events=[json.loads(x) for x in (case/'events.jsonl').read_text(encoding='utf-8').splitlines()] if (case/'events.jsonl').exists() else []
    value={'id':case_id,'label':label,'script':script,'input':list(args),'environment_overrides':extra or {},'exit_code':result.returncode,'stdout':result.stdout.decode('utf-8'),'stderr':result.stderr.decode('utf-8'),'events':events}
    value['passed']=result.returncode==expected and "can't open file" not in value['stderr'] and 'Unexpected boundary' not in value['stderr'] and (validator(value) if validator else True)
    create(case/'result.json',json.dumps(value,ensure_ascii=False,indent=2)+'\n');cases.append(value)
    print(case_id,'PASS' if value['passed'] else 'FAIL',label)

def kinds(v,k):return [e for e in v['events'] if e['kind']==k]
def launched(v,agent):return any(agent in e['argv'] for e in kinds(v,'launch'))
def prompt_present(v,text):return any(text in e.get('argv',[]) or '--message='+text in e.get('argv',[]) for e in kinds(v,'launch'))
prompt='读取 demo.log 并给出摘要\n保留 "引号" 和前导 - 的文字。'
count=0
for agent in ['codex','dsh','cline','aider']:
    for operation in ['check','prompt','resume','package']:
        count+=1;case_id='ON%03d'%count
        script='stock/omarchy-install-ai-cli' if operation=='package' else 'stock/omarchy-agent'
        args=['--package',agent] if operation=='package' else ['--agent',agent]+({'check':['--check'],'prompt':['--prompt',prompt],'resume':['--session','fixture-session']}[operation])
        expected=0 if agent in ['codex','dsh'] else 1
        if operation=='resume' and agent=='dsh':expected=2
        def validate(v,a=agent,o=operation):
            if a in ['cline','aider']:return not kinds(v,'launch')
            if o=='prompt' and a=='codex':return launched(v,a) and prompt_present(v,prompt)
            if o=='prompt' and a=='dsh':return launched(v,'dsh') and any(x['text']==prompt for x in kinds(v,'clipboard')) and not prompt_present(v,prompt)
            if o=='resume' and a=='codex':return any('resume' in x['argv'] and 'fixture-session' in x['argv'] for x in kinds(v,'launch'))
            if o=='package':return v['stdout'].strip()=={'codex':'openai-codex','dsh':'deepseek-dsh'}[a]
            return True
        run(case_id,agent+' '+operation,script,args,validator=validate,expected=expected)
for agent in ['cline','aider']:
    for operation in ['prompt','resume','name']:
        count+=1
        script='adapted/omarchy-default-agent' if operation=='name' else 'adapted/omarchy-agent'
        args=['--installed',agent] if operation=='name' else ['--agent',agent]+(['--prompt',prompt] if operation=='prompt' else ['--continue'])
        run('ON%03d'%count,'adapted '+agent+' '+operation,script,args,expected=2 if operation=='resume' else 0,validator=(lambda v,a=agent: launched(v,a) and prompt_present(v,prompt)) if operation=='prompt' else None)
for agent in ['codex','dsh','cline','aider']:
    count+=1
    adapted=agent in ['cline','aider']
    run('ON%03d'%count,'crash task to '+agent,'stock/omarchy-agent-crash',['4242','demo-app','/usr/bin/demo-app','SIGSEGV'],extra={'FIXTURE_AGENT':agent,'FIXTURE_LAUNCHER':unix(RUN/('adapted' if adapted else 'stock')/'omarchy-agent')},validator=lambda v,a=agent: any('4242' in (e.get('text','')+' '.join(e['argv'])) and 'omarchy-diagnose-crash/SKILL.md' in (e.get('text','')+' '.join(e['argv'])) for e in v['events'] if e['kind']==('clipboard' if a=='dsh' else 'launch')))
count+=1
run('ON%03d'%count,'no default agent keeps task on clipboard','stock/omarchy-agent-crash',['4242'],extra={'FIXTURE_AGENT':''},validator=lambda v:len(kinds(v,'panel'))==1 and len(kinds(v,'clipboard'))==1 and not kinds(v,'launch'))
count+=1
run('ON%03d'%count,'non-numeric PID is rejected','stock/omarchy-agent-crash',['invalid'],expected=1,validator=lambda v:not v['events'])

CD='fc2e22bc6ee647b6b90729ab34a250b1';OOM='d989611b15e44c9dbf31e3c81256e4ed'
def crash(name='demo-app',pid='4242',at=None,user=uid):
    value={'MESSAGE_ID':CD,'_UID':user,'COREDUMP_COMM':name,'COREDUMP_EXE':'/usr/bin/'+name,'COREDUMP_PID':pid,'COREDUMP_SIGNAL_NAME':'SIGSEGV'}
    if at is not None:value['COREDUMP_TIMESTAMP']=str(at*1000000)
    return value
def oom(at=1000):return {'MESSAGE_ID':OOM,'_UID':uid,'USER_UNIT':'fixture.service','__REALTIME_TIMESTAMP':str(at*1000000)}
def notify_count(v,n):return len(kinds(v,'notification'))==n
watch='stock/omarchy-crash-watch'
run('CW001','same program within default dedupe window',watch,journal=[crash(),crash(pid='4243')],validator=lambda v:notify_count(v,1))
run('CW002','different program names notify independently',watch,journal=[crash('alpha'),crash('beta')],validator=lambda v:notify_count(v,2))
run('CW003','failed notification does not start dedupe window',watch,journal=[crash(),crash(pid='4243')],extra={'FIXTURE_FAIL_FIRST_SEND':'1'},validator=lambda v:notify_count(v,2) and [e['delivered'] for e in kinds(v,'notification')]==[False,True])
run('CW004','OOM plus crash at ten seconds and after sixteen seconds',watch,journal=[oom(),crash('browser',at=1010),crash('editor',at=1016)],validator=lambda v:notify_count(v,2) and not any('/usr/bin/browser' in e['argv'] for e in kinds(v,'notification')) and any('/usr/bin/editor' in e['argv'] for e in kinds(v,'notification')))
run('CW005','OOM window also suppresses unrelated program by time',watch,journal=[oom(),crash('unrelated-editor',at=1005)],validator=lambda v:notify_count(v,1))
run('CW006','OOM whole-second tolerance and earlier event',watch,journal=[oom(),crash('minus-one',at=999),crash('minus-two',at=998)],validator=lambda v:notify_count(v,2) and any('/usr/bin/minus-two' in e['argv'] for e in kinds(v,'notification')))
run('CW007','without a default only OOM is announced',watch,journal=[crash(),oom()],extra={'FIXTURE_AGENT':''},validator=lambda v:notify_count(v,1) and not any('omarchy-agent-crash' in e['argv'] for e in kinds(v,'notification')))
run('CW008','other user and malformed PID are filtered',watch,journal=[crash(user=str(int(uid)+1)),crash(pid='bad')],validator=lambda v:notify_count(v,0))

state={'agent':'codex','session':'fixture-session','continue_last':False,'dir':unix(RUN/'work'),'prompt':'登录后读取合成日志','app_id':'org.omarchy.agent','account_env_name':'CODEX_HOME','account_env_value':'/fixture/account-a'}
run('LR001','saved Codex routing restores directory session and account pin','stock/resume-route-only.sh',extra={'FIXTURE_STATE':json.dumps(state,ensure_ascii=False)},validator=lambda v:launched(v,'codex') and any('fixture-session' in e['argv'] and 'CODEX_HOME=/fixture/account-a' in e['argv'] for e in kinds(v,'launch')))
missing=dict(state,dir=unix(RUN/'absent-work'))
run('LR002','missing saved directory reports error before launch','stock/resume-route-only.sh',extra={'FIXTURE_STATE':json.dumps(missing,ensure_ascii=False)},expected=1,validator=lambda v:not kinds(v,'launch') and len(kinds(v,'notification'))==1)
dsh=dict(state,agent='dsh',account_env_name='',account_env_value='')
run('LR003','DSH session request remains rejected by common launcher','stock/resume-route-only.sh',extra={'FIXTURE_STATE':json.dumps(dsh,ensure_ascii=False)},expected=2,validator=lambda v:not kinds(v,'launch'))
dsh_new=dict(dsh,session='')
run('LR004','DSH new task can reopen and keeps prompt on clipboard','stock/resume-route-only.sh',extra={'FIXTURE_STATE':json.dumps(dsh_new,ensure_ascii=False)},validator=lambda v:launched(v,'dsh') and any(e['text']==state['prompt'] for e in kinds(v,'clipboard')))

assert hashes=={name:digest(SOURCE/name) for name in names}
record={'source_commit':'58a8c6aec092c4dd92fce019d941d0dc63794209','source_sha256':hashes,'scope':'Original launcher and watcher scripts; JSON/log/terminal/clipboard/notification boundaries replaced. Resume tests use only the original cmd_run routing function with fixture state consumption. No real agent, model, credentials, system service, core dump or actual crash was used.','adapter_diff':patches,'cases':cases,'passed':sum(x['passed'] for x in cases),'total':len(cases),'source_unchanged':True}
create(RUN/'results.json',json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'passed':record['passed'],'total':record['total'],'adapter_diff':patches},ensure_ascii=False))
assert all(x['passed'] for x in cases), 'Inspect saved output before further writes; do not rerun in this directory.'
