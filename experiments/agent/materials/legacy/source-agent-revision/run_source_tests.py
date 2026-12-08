from pathlib import Path
import os, sys, re, json, hashlib, subprocess, ast

sys.stdout.reconfigure(encoding='utf-8')
BASE = Path(r'/workspace')
ROOT = BASE / 'deliverables/2026-12-03/supporting-materials/source-agent-revision'
SRC = BASE / 'research-basecamp-omarchy-20261130'
RUNTIME = Path(r'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt\dependencies')
BASH = RUNTIME / 'native/git/usr/bin/bash.exe'
if not BASH.is_file():
    BASH = Path(r'D:\App\Git\bin\bash.exe')
NODE = RUNTIME / 'node/bin/node.exe'
RUN = ROOT / 'source-tests-01'
assert not RUN.exists(), 'Existing test run preserved'
RUN.mkdir()
for p in ['mock-bin','home','work','stock','tmp']:
    (RUN/p).mkdir()

def create(p, data):
    with p.open('xb') as f:
        f.write(data if isinstance(data, bytes) else data.encode('utf-8'))

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def unix(p):
    p=str(p).replace('\\','/')
    return '/'+p[0].lower()+p[2:] if len(p)>1 and p[1]==':' else p

source_files=['bin/omarchy-agent','bin/omarchy-install-ai-cli','bin/omarchy-agent-instructions',
 'bin/omarchy-agent-skills-link','bin/omarchy-agent-account-state','bin/omarchy-agent-crash',
 'bin/omarchy-agent-resume','bin/omarchy-default-agent','bin/omarchy-agent-integrate-herdr',
 'bin/omarchy','default/agents/pi/lib/html-to-markdown.ts','default/agents/pi/lib/web-search.ts']
before={p:sha(SRC/p) for p in source_files}
for name in ['omarchy-agent','omarchy-install-ai-cli']:
    create(RUN/'stock'/name,(SRC/'bin'/name).read_bytes())
stubs={
 'omarchy-cmd-missing':'exit 1\n',
 'omarchy-agent-account-home':'exit 0\n',
 'omarchy-launch-tui':'printf "LAUNCH\\0"; printf "%s\\0" "$@"\n',
 'wl-copy':'printf "CLIPBOARD\\0"; cat; printf "\\0"\n',
 'omarchy-notification-send':'exit 0\n',
 'omarchy-i18n':'printf "%s" "$1"\n',
}
for name, body in stubs.items(): create(RUN/'mock-bin'/name,'#!/bin/bash\n'+body)
env={k:v for k,v in os.environ.items() if k in ['SystemRoot','SYSTEMROOT','WINDIR','COMSPEC','PATHEXT']}
env.update({'HOME':unix(RUN/'home'),'PATH':unix(RUN/'mock-bin')+':/usr/bin:/bin',
 'OMARCHY_PATH':unix(RUN/'stock'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8',
 'TMP':str(RUN/'tmp'),'TEMP':str(RUN/'tmp'),'MSYS2_ARG_CONV_EXCL':'*'})
cases=[]
def case(group,name,passed,**details):
    cases.append(dict(id=f'N{len(cases)+1:03}',group=group,name=name,passed=bool(passed),**details))
def run(script,args):
    p=subprocess.run([str(BASH),'--noprofile','--norc',unix(script),*args],cwd=RUN/'work',env=env,capture_output=True,timeout=15)
    return p.returncode,p.stdout.decode('utf-8',errors='replace'),p.stderr.decode('utf-8',errors='replace')

agents=['opencode','agy','copilot','crush','claude','grok','openclaw','codex','cursor-agent','hermes','muse','omp','ori','pi','kimi','qwen','dsh','mcode','freebuff','kilo','devin','amp']
resume={'opencode','agy','claude','codex','pi','kilo'}
packages={'claude':'claude-code','codex':'openai-codex','grok':'grok-cli','opencode':'opencode','copilot':'github-copilot-cli','crush':'crush-bin','cursor-agent':'cursor-cli','agy':'antigravity-cli','muse':'muse-code','omp':'oh-my-pi','ori':'openrouter-ori','kimi':'kimi-code','qwen':'qwen-code','dsh':'deepseek-dsh','mcode':'minimax-code','freebuff':'freebuff','kilo':'kilocode-cli','devin':'devin-cli','amp':'amp-cli'}
prompt='--literal 中文 "quoted"\nsecond line $(printf SHOULD_NOT_RUN) \\ end'
expected={
 'opencode':['opencode','--auto','--prompt',prompt],
 'agy':['agy','--dangerously-skip-permissions','--prompt-interactive',prompt],
 'copilot':['copilot','--allow-all','--interactive',prompt],
 'crush':['crush','run',prompt],
 'claude':['env','-u','CLAUDE_CONFIG_DIR','OMARCHY_AGENT_CLAUDE_HOME=','claude','--permission-mode','auto','--',prompt],
 'grok':['env','-u','GROK_HOME','OMARCHY_AGENT_GROK_HOME=','grok','--permission-mode','bypassPermissions','--',prompt],
 'openclaw':['omarchy-launch-openclaw','--tui','--message',prompt],
 'codex':['env','-u','CODEX_HOME','OMARCHY_AGENT_CODEX_HOME=','codex','--approve-for-me','--',prompt],
 'cursor-agent':['cursor-agent','--yolo','--trust','agent','--',prompt],
 'hermes':['env','-u','HERMES_SESSION_SOURCE','hermes','chat','--yolo','--tui','--query='+prompt],
 'muse':['muse','--approval-mode','never','--',prompt],
 'omp':['omp','--auto-approve','--',prompt],
 'ori':['ori','code','--interactive','--prompt',prompt],
 'pi':['pi',prompt],
 'kimi':['kimi','--prompt',prompt],
 'qwen':['qwen','--yolo','--prompt-interactive='+prompt],
 'dsh':['env','DSH_PERMISSION_MODE=danger-full-access','dsh','web'],
 'mcode':['mcode','--',prompt],
 'freebuff':['freebuff'],
 'kilo':['kilo','--auto','--prompt='+prompt],
 'devin':['devin','--permission-mode','dangerous','--respect-workspace-trust','false','--',prompt],
 'amp':['bash','-c','printf "%s\\n" "$1" | exec "$0" --dangerously-allow-all','amp',prompt],
}
for agent in agents:
    rc,out,err=run(RUN/'stock/omarchy-agent',['--check','--agent',agent])
    case('launch',agent+' registered',rc==0,agent=agent,exit_code=rc,stderr=err)
    rc,out,err=run(RUN/'stock/omarchy-agent',['--agent',agent,'--prompt',prompt])
    fields=out.split('\0')
    argv=fields[fields.index('LAUNCH')+1:-1] if 'LAUNCH' in fields else []
    wants=['--app-id=org.omarchy.agent']+(['--title=◆ Antigravity'] if agent=='agy' else [])+expected[agent]
    clip=fields[1] if fields and fields[0]=='CLIPBOARD' else None
    case('prompt',agent+' prompt route',rc==0 and argv==wants and (clip==prompt if agent in {'dsh','freebuff'} else clip is None),agent=agent,exit_code=rc,argv=argv,clipboard=clip,stderr=err)
    rc,out,err=run(RUN/'stock/omarchy-agent',['--check','--agent',agent,'--session','synthetic-session'])
    case('resume',agent+' resume boundary',rc==(0 if agent in resume else 2),agent=agent,exit_code=rc,stdout=out,stderr=err)
    rc,out,err=run(RUN/'stock/omarchy-install-ai-cli',['--package',agent])
    case('package',agent+' package mapping',rc==(0 if agent in packages else 1) and (out.strip()==packages[agent] if agent in packages else True),agent=agent,exit_code=rc,stdout=out,stderr=err)
for agent in ['aider','goose','cline','mini']:
    rc,out,err=run(RUN/'stock/omarchy-agent',['--check','--agent',agent])
    case('unlisted',agent+' rejected',rc==1 and 'Unsupported default agent' in err,agent=agent,exit_code=rc,stderr=err)
rc,out,err=run(RUN/'stock/omarchy-agent',['--check','--agent','opencode','--session','x','--continue'])
case('resume','mutually exclusive flags',rc==2,exit_code=rc,stderr=err)

instruction=(SRC/'bin/omarchy-agent-instructions').read_text(encoding='utf-8')
skill_text=(SRC/'bin/omarchy-agent-skills-link').read_text(encoding='utf-8')
skill_names=sorted(x.name for x in (SRC/'default/agents/skills').iterdir() if (x/'SKILL.md').is_file())
link_map=dict(re.findall(r'^  \[([^]]+)\]="([^\n]+)"$',instruction,re.M))
case('source','seven packaged skills',len(skill_names)==7,skills=skill_names)
case('source','native shared instructions exclusions','omp | kimi | dsh) ;;' in instruction and 'crush | amp) link' in instruction,links=link_map)
case('source','skills source follows package or development root','skills="$root/default/agents/skills"' in skill_text and 'dirs=(~/.agents/skills ~/.claude/skills ~/.codex/skills ~/.pi/agent/skills ~/.gemini/config/skills ~/.hermes/skills)' in skill_text)
tree=ast.parse((SRC/'bin/omarchy-agent-account-state').read_text(encoding='utf-8'))
provider_spec=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROVIDERS' for t in n.targets))
case('source','three same-client account schemas',set(provider_spec)=={'claude','codex','grok'},providers=provider_spec)
case('source','memory directories remain client owned','memory' in provider_spec['grok']['shared_dirs'] and 'sessions' in provider_spec['codex']['shared_dirs'])
rc,out,err=run(SRC/'bin/omarchy',['agent','crash','--help'])
case('command','command metadata help without execution',rc==0 and 'crash' in out and 'pid' in out,exit_code=rc,stdout=out,stderr=err)

herdr=(SRC/'bin/omarchy-agent-integrate-herdr').read_text(encoding='utf-8')
herdr_agents=re.findall(r'^  ([a-z-]+)\) target=',herdr,re.M)
matrix=[]
for a in agents:
    matrix.append({'agent':a,'package':packages.get(a,'base package' if a=='pi' else 'dedicated installer'),'resume':a in resume,'herdr':a in herdr_agents,'instructions_link':link_map.get(a,''),'desktop_template':(SRC/f'default/applications/omarchy-agent-{a}.desktop').exists()})
create(RUN/'support-matrix.json',json.dumps(matrix,ensure_ascii=False,indent=2))
after={p:sha(SRC/p) for p in source_files}
case('integrity','all inspected source hashes unchanged',before==after)
create(RUN/'results.json',json.dumps({'date':'2026-12-03','source_commit':'58a8c6aec092c4dd92fce019d941d0dc63794209','scope':'Isolated source execution with terminal, clipboard, presence and account-home doubles; no live agent, model call or system modification','counts':{'total':len(cases),'passed':sum(x['passed'] for x in cases),'failed':sum(not x['passed'] for x in cases)},'source_hashes':before,'cases':cases},ensure_ascii=False,indent=2))
print(json.dumps({'bash':str(BASH),'total':len(cases),'passed':sum(x['passed'] for x in cases),'failures':[x for x in cases if not x['passed']],'resume':sorted(resume),'herdr_count':len(herdr_agents),'skills':skill_names},ensure_ascii=False,indent=2))
