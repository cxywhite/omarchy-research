import sys,gzip
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
p,env=case('os-source-details')
release=os.uname().release
kernel=pathlib.Path('/usr/lib/modules')/release/'pkgbase'
if kernel.exists():
    pkg=kernel.read_text().strip();print('KERNEL_PACKAGE',pkg)
    run('os-kernel-package',['pacman','-Qi',pkg],env,p/'work')
    run('os-kernel-files',['pacman','-Ql',pkg],env,p/'work')
for name in ['omarchy-update','omarchy-update-boot','omarchy-update-requires-free-space','omarchy-update-lock','omarchy-update-stay-awake','omarchy-update-restart']:
    source=ROOT/'os-sources'/name
    if source.exists():print('OS_SOURCE',name,source.read_text())
for dirname in ['/usr/share/omarchy/install/config','/etc/systemd','/etc/sysctl.d','/usr/lib/sysctl.d','/usr/share/libalpm/hooks','/etc/libalpm/hooks']:
    directory=pathlib.Path(dirname)
    if directory.exists():print('CONFIG_CANDIDATES',dirname,[f.name for f in directory.iterdir() if f.is_file() and any(s in f.name.lower() for s in ['sched','cpu','oom','zram','snap','limine','vm','memory','sysctl'])])
for name in ['/etc/systemd/zram-generator.conf','/usr/share/omarchy/install/config/snapper.sh','/usr/share/omarchy/install/config/zram.sh','/usr/share/omarchy/install/config/sysctl.sh','/usr/lib/systemd/system/systemd-oomd.service','/usr/lib/systemd/system/limine-snapper-sync.service','/etc/limine-snapper-sync.conf']:
    source=pathlib.Path(name)
    if source.exists() and source.is_file():
        data=source.read_bytes();dest=ROOT/'os-sources'/name.strip('/').replace('/','__')
        write(dest,data);print('OS_CONFIG',name,data.decode(errors='replace'))
conf=pathlib.Path('/proc/config.gz')
if conf.exists():
    selected=[line for line in gzip.decompress(conf.read_bytes()).decode().splitlines() if any(s in line for s in ['CONFIG_SCHED_','CONFIG_CGROUP','CONFIG_FAIR_GROUP','CONFIG_RT_GROUP','CONFIG_PREEMPT','CONFIG_BTRFS','CONFIG_ZRAM','CONFIG_PSI','CONFIG_HZ='])]
    print('KERNEL_CONFIG_SELECTED','\n'.join(selected));write(ROOT/'evidence/kernel-config-selected.txt','\n'.join(selected))
for kind in ['plain','symlink-internal','symlink-external']:
    for mode in ['chat','auto']:
        label='goose-rules-'+kind+'-'+mode;p,env,argv=prepare('goose',label)
        env['GOOSE_MODE']=mode;marker='RULE_MATRIX_'+kind+'_'+mode+'_639d'
        if kind=='plain':write(p/'work/AGENTS.md',marker+'\n')
        else:
            target=(p/'work/shared-rule.md') if kind=='symlink-internal' else (ROOT/'shared'/(label+'.md'))
            write(target,marker+'\n');(p/'work/AGENTS.md').symlink_to(target)
        result=run(label,argv+['Reply only OMARCHY_SUPPLEMENT_OK. Do not call tools.'],env,p/'work',timeout=30)
        events=capture(p);item={'kind':kind,'mode':mode,'exit_code':result['exit_code'],'marker_in_context':marker in json.dumps(events),'file_readback':(p/'work/AGENTS.md').read_text(),'resolved':str((p/'work/AGENTS.md').resolve())}
        write(ROOT/'evidence'/(label+'-result.json'),json.dumps(item,indent=2));print('GOOSE_RULE_MATRIX',json.dumps(item))
