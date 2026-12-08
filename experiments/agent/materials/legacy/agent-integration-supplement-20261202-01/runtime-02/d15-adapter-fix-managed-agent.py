import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
corehash=hashlib.sha256((ROOT/'runtime-adapter.py').read_bytes()).hexdigest()
def strings(value):
    if isinstance(value,str):yield value
    elif isinstance(value,list):
        for v in value:yield from strings(v)
    elif isinstance(value,dict):
        for v in value.values():yield from strings(v)
prompt=json.loads((ROOT/'cases/adapter-real-cline/requests.json').read_text())[0]['body']['messages']
prompt=next(s for m in prompt if m.get('role')=='user' for s in strings(m.get('content')) if s.startswith('--literal-leading-option'))
for agent in ['opencode','goose']:
    p,env,argv=prepare(agent,'adapter-fixed-'+agent)
    prompted=(argv+['--','{prompt}']) if agent=='opencode' else (argv[:-1]+['--text={prompt}'])
    desc=p/'descriptor.json';write(desc,json.dumps({'name':agent,'interactive':argv+['Reply with the standard integration success marker.'],'prompted':prompted},indent=2))
    result=run('adapter-fixed-'+agent,['/usr/bin/python3','-B',str(ROOT/'runtime-adapter.py'),'--descriptor',str(desc),'--prompt='+prompt],env,p/'work',timeout=70)
    events=capture(p)
    same=any(prompt==s for e in events for m in e['body'].get('messages',[]) if m.get('role')=='user' for s in strings(m.get('content')))
    item={'agent':agent,'exit_code':result['exit_code'],'prompt_exact_in_request':same,'marker':MARKER in result['stdout'],'core_hash_unchanged':corehash==hashlib.sha256((ROOT/'runtime-adapter.py').read_bytes()).hexdigest(),'descriptor':json.loads(desc.read_text())}
    write(ROOT/'evidence'/('adapter-fixed-'+agent+'-result.json'),json.dumps(item,indent=2));print('ADAPTER_FIXED_RESULT',json.dumps(item))
p,env,argv=prepare('goose','managed-goose-mcp',scenario='tools',tools=True)
tracer='import sys,os,pathlib,json\nsys.path.insert(0,'+repr(str(ROOT))+')\nfrom lab import write\np=pathlib.Path(sys.argv[2]).parent\ncgroup=pathlib.Path("/proc/self/cgroup").read_text().strip().split("::",1)[1]\nbase=pathlib.Path("/sys/fs/cgroup"+cgroup)\nrecord={"pid":os.getpid(),"ppid":os.getppid(),"cgroup":cgroup,"limits":{n:(base/n).read_text().strip() for n in ["cpu.max","memory.max","pids.max"]}}\nwrite(p/("mcp-process-"+str(os.getpid())+".json"),json.dumps(record,indent=2))\nos.execv("/usr/bin/python3",["/usr/bin/python3","-B",'+repr(str(ROOT/'fixture-tools.py'))+']+sys.argv[1:])\n'
write(ROOT/'mcp-process-tracer.py',tracer)
extindex=argv.index('--with-extension')+1
argv[extindex]='fixture:/usr/bin/python3 -B '+str(ROOT/'mcp-process-tracer.py')+' --root '+str(p/'work')
write(p/'managed-argv.json',json.dumps(argv+['Read the isolated test log, check its configuration and write the fixture summary.']))
runner=r"""import sys,pathlib,os,json,subprocess,time
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from lab import write
p=pathlib.Path(sys.argv[1]);assert p.name=='managed-goose-mcp'
cg=pathlib.Path('/proc/self/cgroup').read_text().strip().split('::',1)[1];base=pathlib.Path('/sys/fs/cgroup'+cg)
def state():return {n:(base/n).read_text().strip() for n in ['cpu.max','cpu.stat','memory.max','memory.current','memory.peak','pids.max','pids.current','cgroup.procs'] if (base/n).exists()}
initial=state();args=json.loads((p/'managed-argv.json').read_text());start=time.monotonic()
child=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
stdout,stderr=child.communicate(timeout=70)
print('AGENT_STDOUT\n'+stdout+'\nAGENT_STDERR\n'+stderr,flush=True)
write(p/'managed-agent-process.json',json.dumps({'runner_pid':os.getpid(),'agent_pid':child.pid,'cgroup':cg,'before':initial,'after':state(),'exit_code':child.returncode,'elapsed_seconds':time.monotonic()-start,'agent_pid_gone':not pathlib.Path('/proc/'+str(child.pid)).exists()},indent=2))
sys.exit(child.returncode)
"""
write(ROOT/'managed-agent-runner.py',runner)
unit='omarchy-lab-r02-agent-goose'
pre=run('managed-goose-unit-preflight',['systemctl','--user','show',unit+'.scope','-p','LoadState'],env,p/'work');assert 'LoadState=not-found' in pre['stdout']
args=['systemd-run','--user','--scope','--unit='+unit,'-p','CPUQuota=50%','-p','MemoryMax=1G','-p','TasksMax=256','/usr/bin/python3','-B',str(ROOT/'managed-agent-runner.py'),str(p)]
result=run('managed-goose-mcp',args,env,p/'work',timeout=100)
events=capture(p)
proc=json.loads((p/'managed-agent-process.json').read_text());tools=[json.loads(f.read_text()) for f in p.glob('mcp-process-*.json')]
item={'exit_code':result['exit_code'],'agent':proc,'tool_processes':tools,'all_tools_same_cgroup':bool(tools) and all(t['cgroup']==proc['cgroup'] for t in tools),'tool_pids_gone':all(not pathlib.Path('/proc/'+str(t['pid'])).exists() for t in tools),'tool_calls':[json.loads(x)['tool'] for x in (p/'work/tool-calls.jsonl').read_text().splitlines()] if (p/'work/tool-calls.jsonl').exists() else [],'summary_exists':(p/'work/summary.json').exists(),'request_count':len(events)}
write(ROOT/'evidence/managed-agent-result.json',json.dumps(item,indent=2));print('MANAGED_AGENT_RESULT',json.dumps(item))
