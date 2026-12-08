import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v3 import *
tracer='import sys,os,pathlib,json\nsys.path.insert(0,'+repr(str(ROOT))+')\nfrom lab import write\np=pathlib.Path(sys.argv[2]).parent\ncgroup=pathlib.Path("/proc/self/cgroup").read_text().strip().split("::",1)[1]\nbase=pathlib.Path("/sys/fs/cgroup"+cgroup)\nlimits={n:((base/n).read_text().strip() if (base/n).is_file() else None) for n in ["cpu.max","memory.max","pids.max"]}\nrecord={"pid":os.getpid(),"ppid":os.getppid(),"cgroup":cgroup,"limits":limits}\nwrite(p/("mcp-process-"+str(os.getpid())+".json"),json.dumps(record,indent=2))\nos.execv("/usr/bin/python3",["/usr/bin/python3","-B",'+repr(str(ROOT/'fixture-tools.py'))+']+sys.argv[1:])\n'
write(ROOT/'mcp-process-tracer-v2.py',tracer)
p,env,argv=prepare('goose','goose-scope-deadline-fixed',scenario='delay_long',tools=True)
argv[argv.index('--with-extension')+1]='fixture:/usr/bin/python3 -B '+str(ROOT/'mcp-process-tracer-v2.py')+' --root '+str(p/'work')
unit='omarchy-lab-r02-agent-deadline-fixed'
pre=run('deadline-fixed-preflight',['systemctl','--user','show',unit+'.scope','-p','LoadState'],env,p/'work');assert 'LoadState=not-found' in pre['stdout']
args=['systemd-run','--user','--scope','--unit='+unit,'-p','RuntimeMaxSec=5s','-p','SendSIGKILL=no','-p','MemoryMax=1G','-p','TasksMax=256']+argv+['Read the fixture log and configuration, then write the fixture summary.']
result=run('goose-scope-deadline-fixed',args,env,p/'work',timeout=25)
events=capture(p,'deadline-requests.json')
traces=[json.loads(f.read_text()) for f in p.glob('mcp-process-*.json')]
state=run('deadline-fixed-scope-after',['systemctl','--user','show',unit+'.scope','-p','LoadState','-p','ActiveState','-p','Result','-p','ControlGroup'],env,p/'work')
assert traces and all(t['cgroup'].endswith(unit+'.scope') for t in traces)
remaining=[]
for f in pathlib.Path('/proc').iterdir():
    if not f.name.isdigit():continue
    try:
        if unit+'.scope' in (f/'cgroup').read_text():remaining.append(int(f.name))
    except (FileNotFoundError,PermissionError,ProcessLookupError):pass
api('/__scenario?case='+p.name+'&mode=tools')
recovery=run('goose-scope-deadline-fixed-recovered',argv+['Read the fixture log and configuration, then write the fixture summary.'],env,p/'work',timeout=30)
all_events=capture(p,'recovery-requests.json')
calls=[json.loads(x)['tool'] for x in (p/'work/tool-calls.jsonl').read_text().splitlines()] if (p/'work/tool-calls.jsonl').exists() else []
item={'exit_code':result['exit_code'],'scope_state':state['stdout'],'task_tool_names':[[t['function']['name'] for t in e['body'].get('tools',[])] for e in events if e.get('phase')=='task'],'deadline_mcp_processes':traces,'remaining_scope_pids':remaining,'deadline_mcp_pids_gone':all(not pathlib.Path('/proc/'+str(t['pid'])).exists() for t in traces),'recovery_exit':recovery['exit_code'],'recovery_tools':calls,'summary':json.loads((p/'work/summary.json').read_text()) if (p/'work/summary.json').exists() else None,'recovery_no_extension_error':'Failed to start extension' not in recovery['stderr']}
write(ROOT/'evidence/goose-scope-deadline-fixed-result.json',json.dumps(item,indent=2));print('SCOPE_DEADLINE_FIXED',json.dumps(item))
assert item['recovery_exit']==0 and len(calls)==3 and not remaining and item['deadline_mcp_pids_gone']
p,env=case('final-readonly-audit')
run('final-package-version',['pacman','-Q','omarchy','linux-omarchy'],env,p/'work')
run('final-snapshot-service',['systemctl','show','limine-snapper-sync.service','-p','LoadState','-p','ActiveState','-p','SubState','-p','ExecStart'],env,p/'work')
run('final-effective-tuning',['sysctl','net.core.default_qdisc','net.ipv4.tcp_congestion_control','vm.swappiness','vm.vfs_cache_pressure','vm.page-cluster','vm.watermark_boost_factor','vm.watermark_scale_factor','vm.dirty_background_bytes','vm.dirty_bytes','vm.dirty_writeback_centisecs','kernel.sched_bore'],env,p/'work')
before=json.loads((ROOT/'evidence/before-hashes.json').read_text());checks={name:hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest()==expected for name,expected in before.items()}
owned=[]
for proc in pathlib.Path('/proc').iterdir():
    if not proc.name.isdigit():continue
    try:
        cmd=(proc/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
        if str(ROOT) in cmd:owned.append({'pid':int(proc.name),'command':cmd,'cwd':str((proc/'cwd').resolve()),'starttime':(proc/'stat').read_text().rsplit(')',1)[1].split()[19]})
    except (FileNotFoundError,PermissionError,ProcessLookupError):pass
item={'system_hash_checks':checks,'all_system_hashes_unchanged':all(checks.values()),'owned_processes':owned}
write(ROOT/'evidence/pre-shutdown-integrity.json',json.dumps(item,indent=2));print('PRE_SHUTDOWN_INTEGRITY',json.dumps(item))
