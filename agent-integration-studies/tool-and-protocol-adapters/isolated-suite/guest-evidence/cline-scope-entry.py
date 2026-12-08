import sys,pathlib,os,json
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from lab import ROOT,write
p=pathlib.Path.cwd().parent;assert p==ROOT/'cases/managed-cline-existing-hub'
exe=pathlib.Path(sys.argv[1]);assert exe==ROOT/'packages/cline/bin/cline'
record={'pid':os.getpid(),'cgroup':pathlib.Path('/proc/self/cgroup').read_text().strip(),'command':sys.argv[1:]}
write(p/'foreground-process.json',json.dumps(record,indent=2))
os.execv(str(exe),sys.argv[1:])
