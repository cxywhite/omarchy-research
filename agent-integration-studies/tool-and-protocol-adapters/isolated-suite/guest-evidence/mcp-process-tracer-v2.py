import sys,os,pathlib,json
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from lab import write
p=pathlib.Path(sys.argv[2]).parent
cgroup=pathlib.Path("/proc/self/cgroup").read_text().strip().split("::",1)[1]
base=pathlib.Path("/sys/fs/cgroup"+cgroup)
limits={n:((base/n).read_text().strip() if (base/n).is_file() else None) for n in ["cpu.max","memory.max","pids.max"]}
record={"pid":os.getpid(),"ppid":os.getppid(),"cgroup":cgroup,"limits":limits}
write(p/("mcp-process-"+str(os.getpid())+".json"),json.dumps(record,indent=2))
os.execv("/usr/bin/python3",["/usr/bin/python3","-B",'/var/tmp/omarchy-agent-supplement-20261202-02/fixture-tools.py']+sys.argv[1:])
