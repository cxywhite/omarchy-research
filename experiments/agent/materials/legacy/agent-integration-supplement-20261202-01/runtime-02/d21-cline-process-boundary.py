import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v3 import *
def hubs():
    out=[]
    for f in pathlib.Path('/proc').iterdir():
        if not f.name.isdigit():continue
        try:
            cmd=(f/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
            if str(ROOT/'packages/cline/bin/cline') in cmd and '--cline-hub-daemon' in cmd:out.append({'pid':int(f.name),'command':cmd,'cgroup':(f/'cgroup').read_text().strip()})
        except (FileNotFoundError,PermissionError,ProcessLookupError):pass
    return out
before=hubs();assert len(before)==1
p,env,argv=prepare('cline','managed-cline-existing-hub')
wrapper=r"""import sys,pathlib,os,json
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from lab import ROOT,write
p=pathlib.Path.cwd().parent;assert p==ROOT/'cases/managed-cline-existing-hub'
exe=pathlib.Path(sys.argv[1]);assert exe==ROOT/'packages/cline/bin/cline'
record={'pid':os.getpid(),'cgroup':pathlib.Path('/proc/self/cgroup').read_text().strip(),'command':sys.argv[1:]}
write(p/'foreground-process.json',json.dumps(record,indent=2))
os.execv(str(exe),sys.argv[1:])
"""
write(ROOT/'cline-scope-entry.py',wrapper)
unit='omarchy-lab-r02-agent-cline'
pre=run('managed-cline-preflight',['systemctl','--user','show',unit+'.scope','-p','LoadState'],env,p/'work');assert 'LoadState=not-found' in pre['stdout']
args=['systemd-run','--user','--scope','--unit='+unit,'-p','CPUQuota=100%','-p','MemoryMax=1G','-p','TasksMax=256','/usr/bin/python3','-B',str(ROOT/'cline-scope-entry.py')]+argv+['Reply with the standard integration success marker. Do not call tools.']
result=run('managed-cline-existing-hub',args,env,p/'work',timeout=45)
events=capture(p);after=hubs();front=json.loads((p/'foreground-process.json').read_text())
item={'exit_code':result['exit_code'],'marker':MARKER in result['stdout'],'foreground':front,'foreground_pid_gone':not pathlib.Path('/proc/'+str(front['pid'])).exists(),'hubs_before':before,'hubs_after':after,'same_hub_pids':[x['pid'] for x in before]==[x['pid'] for x in after],'hub_outside_foreground_scope':all(x['cgroup']!=front['cgroup'] for x in after),'request_count':len(events)}
write(ROOT/'evidence/cline-scope-hub-result.json',json.dumps(item,indent=2));print('CLINE_SCOPE_HUB_RESULT',json.dumps(item))
