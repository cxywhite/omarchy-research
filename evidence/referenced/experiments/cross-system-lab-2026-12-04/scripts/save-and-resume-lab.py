"""Serial transitions of experimental VMs through saved states only."""
import argparse
import json
import pathlib
import subprocess
import time

ROOT=pathlib.Path(__file__).resolve().parents[1]
VBOX=r'D:\App\VirtualBox\VBoxManage.exe'
MACHINES={'arch':('Arch-Matched-Comparison-20261204',22408,'lab'),
          'omarchy':('Omarchy-Resume-Comparison-20261204',22407,'wt')}
p=argparse.ArgumentParser()
p.add_argument('--source',choices=list(MACHINES),required=True)
p.add_argument('--target',choices=list(MACHINES)+['none'],required=True)
p.add_argument('--label',required=True)
a=p.parse_args()
assert a.source!=a.target and a.label.replace('-','').isalnum()
ledger=ROOT/'evidence'/(a.label+'.jsonl')
assert not ledger.exists()
source,port,user=MACHINES[a.source]

with ledger.open('x',encoding='utf8') as journal:
    def run(args,check=True):
        result=subprocess.run(args,capture_output=True,text=True,timeout=90)
        item={'command':args,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr}
        journal.write(json.dumps(item)+'\n');journal.flush()
        if check and result.returncode:raise RuntimeError(item)
        return result
    original=run([VBOX,'showvminfo','Omarchy','--machinereadable']).stdout
    assert 'VMState="saved"' in original.splitlines()
    running=run([VBOX,'list','runningvms']).stdout.strip().splitlines()
    assert len(running)==1 and running[0].startswith('"'+source+'" ')
    ssh=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
         '-o','UserKnownHostsFile='+str(ROOT/'access/known-hosts'),'-o','ConnectTimeout=5',
         '-i',str(ROOT/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1']
    active=run(ssh+["systemctl list-units 'crossbench-*' 'crossagent-*' --type=service --state=running --no-legend --plain"]).stdout.strip()
    assert not active,'An experiment is still active'
    for unit in ['system.slice','user.slice']:
        assert run(ssh+['systemctl show '+unit+' -p AllowedCPUs --value']).stdout.strip()==''
    if a.target!='none':
        destination,new_port,new_user=MACHINES[a.target]
        target_before=run([VBOX,'showvminfo',destination,'--machinereadable']).stdout
        assert 'VMState="saved"' in target_before.splitlines()
    run([VBOX,'controlvm',source,'savestate'])
    assert not run([VBOX,'list','runningvms']).stdout.strip()
    assert 'VMState="saved"' in run([VBOX,'showvminfo',source,'--machinereadable']).stdout.splitlines()
    if a.target!='none':
        run([VBOX,'startvm',destination,'--type','headless'])
        running=run([VBOX,'list','runningvms']).stdout.strip().splitlines()
        assert len(running)==1 and running[0].startswith('"'+destination+'" ')
        ssh[ssh.index(str(port))]=str(new_port)
        ssh[-1]=new_user+'@127.0.0.1'
        for _ in range(20):
            if run(ssh+['true'],False).returncode==0:break
            time.sleep(1)
        else:raise RuntimeError('Inspect resumed state before proceeding')
    original_after=run([VBOX,'showvminfo','Omarchy','--machinereadable']).stdout
    assert original_after==original,'Original VM metadata changed'
print(json.dumps({'source_saved':a.source,'target_running':a.target,'original_preserved':True}))
