import sys,pathlib,os,json,subprocess,time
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
