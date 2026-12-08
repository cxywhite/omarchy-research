import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
write(ROOT/'runtime-adapter.py','"""Experimental descriptor-based real CLI runner for isolated integration cases."""\nimport argparse,json,os,pathlib\nROOT=pathlib.Path(\'/var/tmp/omarchy-agent-supplement-20261202-02\')\ndef build_argv(description,prompt=None):\n    if set(description)!={\'name\',\'interactive\',\'prompted\'}:raise ValueError(\'Unexpected descriptor fields\')\n    if not isinstance(description[\'name\'],str) or not description[\'name\']:raise ValueError(\'Missing name\')\n    template=description[\'prompted\'] if prompt is not None else description[\'interactive\']\n    if not isinstance(template,list) or not template or any(not isinstance(t,str) for t in template):raise ValueError(\'Expected an argv array\')\n    if sum(t.count(\'{prompt}\') for t in description[\'prompted\'])!=1:raise ValueError(\'Expected one prompt slot\')\n    if any(\'{prompt}\' in t for t in description[\'interactive\']):raise ValueError(\'Default argv cannot require a prompt\')\n    return [token.replace(\'{prompt}\',prompt if prompt is not None else \'\') for token in template]\nparser=argparse.ArgumentParser()\nparser.add_argument(\'--descriptor\',required=True)\nparser.add_argument(\'--prompt\')\nargs=parser.parse_args()\npath=pathlib.Path(args.descriptor).resolve()\nif not path.is_relative_to(ROOT/\'cases\'):raise ValueError(\'Descriptor must belong to the isolated cases\')\nif not pathlib.Path.cwd().resolve().is_relative_to(ROOT/\'cases\'):raise ValueError(\'Working directory outside isolated cases\')\ndescription=json.loads(path.read_text());argv=build_argv(description,args.prompt)\nexe=pathlib.Path(argv[0]).resolve()\nif not exe.is_relative_to(ROOT) or not exe.is_file():raise ValueError(\'Expected a verified isolated executable\')\nprint(\'ADAPTER_ARGV \'+json.dumps({\'agent\':description[\'name\'],\'argv\':argv}),flush=True)\nos.execvpe(str(exe),argv,dict(os.environ))\n')
core_before=hashlib.sha256((ROOT/'runtime-adapter.py').read_bytes()).hexdigest()
prompt='--literal-leading-option\nSecond line: "double" and \'single\'; $(printf NOT_EXECUTED); C:\\test path\\item\nChinese: 多行提示词与参数完整传递'
def strings(value):
    if isinstance(value,str):yield value
    elif isinstance(value,list):
        for v in value:yield from strings(v)
    elif isinstance(value,dict):
        for v in value.values():yield from strings(v)
results=[]
for agent in ['opencode','cline','goose']:
    p,env,argv=prepare(agent,'adapter-real-'+agent)
    description={'name':agent,'interactive':argv+['Reply only OMARCHY_SUPPLEMENT_OK.'],'prompted':argv+['{prompt}']}
    desc=p/'descriptor.json';write(desc,json.dumps(description,indent=2))
    result=run('adapter-real-'+agent,['/usr/bin/python3','-B',str(ROOT/'runtime-adapter.py'),'--descriptor',str(desc),'--prompt='+prompt],env,p/'work',timeout=70)
    events=capture(p)
    same=any(prompt==s for e in events for m in e['body'].get('messages',[]) if m.get('role')=='user' for s in strings(m.get('content')))
    item={'agent':agent,'exit_code':result['exit_code'],'prompt_exact_in_request':same,'marker':MARKER in result['stdout'],'core_hash_unchanged':core_before==hashlib.sha256((ROOT/'runtime-adapter.py').read_bytes()).hexdigest(),'descriptor_lines':len(desc.read_text().splitlines())}
    results.append(item);print('ADAPTER_REAL_RESULT',json.dumps(item))
write(ROOT/'evidence/adapter-real-results.json',json.dumps(results,indent=2))
for agent in ['cline','goose']:
    p,env,argv=prepare(agent,'crash-handoff-'+agent)
    bindir=p/'bin';bindir.mkdir();env['PATH']=str(bindir)+':'+env['PATH']
    desc=p/'descriptor.json';write(desc,json.dumps({'name':agent,'interactive':argv+['Reply only OMARCHY_SUPPLEMENT_OK.'],'prompted':argv+['{prompt}']},indent=2))
    shim='#!/usr/bin/python3\nimport sys,os\nassert len(sys.argv)==3 and sys.argv[1]=="--prompt"\nos.execv("/usr/bin/python3",["/usr/bin/python3","-B",'+repr(str(ROOT/'runtime-adapter.py'))+',"--descriptor",'+repr(str(desc))+',"--prompt="+sys.argv[2]])\n'
    write(bindir/'omarchy-agent',shim,0o755)
    corefixture='#!/usr/bin/python3\nimport sys\nassert sys.argv[1:]==["list","424242","--no-pager","--no-legend"]\nprint("Wed 2026-12-02 22:00:00 CST 424242 fixture-agent SIGABRT")\n'
    write(bindir/'coredumpctl',corefixture,0o755)
    bad=run('crash-invalid-pid-'+agent,[str(ROOT/'originals/omarchy-agent-crash'),'invalid'],env,p/'work')
    result=run('crash-handoff-'+agent,[str(ROOT/'originals/omarchy-agent-crash'),'424242','fixture-agent','/synthetic/fixture-agent','SIGABRT'],env,p/'work',timeout=55)
    events=capture(p);body=json.dumps(events)
    expected=['424242','fixture-agent','/synthetic/fixture-agent','SIGABRT','Wed 2026-12-02 22:00:00 CST','/usr/share/omarchy/default/agents/skills/diagnose-crash/SKILL.md']
    item={'agent':agent,'invalid_pid_exit':bad['exit_code'],'exit_code':result['exit_code'],'fields_received':{s:s in body for s in expected},'requests':len(events)}
    write(ROOT/'evidence'/('crash-handoff-'+agent+'-result.json'),json.dumps(item,indent=2));print('CRASH_HANDOFF_RESULT',json.dumps(item))
p,env,argv=prepare('goose','goose-shared-rule-fixed')
shared=ROOT/'shared/goose-rule-explicit.md';marker='GOOSE_SHARED_RULE_FIXED_a59d2c';write(shared,marker+'\n')
(p/'work/AGENTS.md').symlink_to(shared)
argv=argv[:-1]+['--system',shared.read_text(),argv[-1]]
result=run('goose-shared-rule-fixed',argv+['Reply only OMARCHY_SUPPLEMENT_OK. Do not call tools.'],env,p/'work',timeout=25)
events=capture(p)
item={'exit_code':result['exit_code'],'rule_in_context':marker in json.dumps(events),'symlink_retained':(p/'work/AGENTS.md').is_symlink(),'shared_rule_sha256':hashlib.sha256(shared.read_bytes()).hexdigest(),'method':'Load shared rule explicitly through the documented --system argument'}
write(ROOT/'evidence/goose-shared-rule-fixed-result.json',json.dumps(item,indent=2));print('SHARED_RULE_FIXED',json.dumps(item))
