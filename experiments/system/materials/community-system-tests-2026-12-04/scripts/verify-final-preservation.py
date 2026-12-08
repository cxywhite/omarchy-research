"""Read-only verification of original VM metadata, final saved states and protected bytes."""
import hashlib,json,pathlib,subprocess,time,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1];VBOX=r'D:\App\VirtualBox\VBoxManage.exe'
dest=ROOT/'validation/final-preservation-state-01.json';assert not dest.exists()
def run(args):
    r=subprocess.run([VBOX]+args,capture_output=True,text=True,timeout=30)
    assert r.returncode==0,r.stderr
    return r.stdout
assert not run(['list','runningvms']).strip(),'Finish by preserving the current VM in saved state first'
ledger=[json.loads(l) for l in (ROOT/'evidence/cs-omarchy-authorized-reset-01.jsonl').read_text(encoding='utf-8').splitlines()]
names=['Omarchy','Omarchy-Resume-Comparison-20261204','Arch-Matched-Comparison-20261204']
baseline={n:next(v['stdout'] for v in ledger if v.get('args',[])[:2]==['showvminfo',n]) for n in names}
records=[]
for name in names+['arch-pressure-4g-2026-12-04','omarchy-pressure-4g-2026-12-04']:
    info=run(['showvminfo',name,'--machinereadable']);values=dict(l.split('=',1) for l in info.splitlines() if '=' in l)
    assert values['VMState']=='"saved"'
    if name in baseline:assert info==baseline[name]
    config=pathlib.Path(json.loads(values['CfgFile']));tree=ET.fromstring(config.read_bytes())
    machine=next(e for e in tree.iter() if e.tag.rsplit('}',1)[-1]=='Machine')
    state=config.parent/machine.attrib['stateFile'];assert state.is_file()
    records.append({'name':name,'state':'saved','configuration':str(config),'saved_state':str(state),'saved_state_bytes':state.stat().st_size,'original_metadata_unchanged':True if name in baseline else None})
backup=ROOT/'backups/pressure-omarchy-preserved-01';manifest=json.loads((backup/'manifest.json').read_text(encoding='utf-8'));verified=[]
for entry in manifest:
    p=backup/entry['file'];assert p.resolve().is_relative_to(backup.resolve()) and p.is_file() and p.stat().st_size==entry['bytes']
    h=hashlib.sha256();start=time.monotonic();done=0;next_notice=2*1024**3
    with p.open('rb') as f:
        for block in iter(lambda:f.read(8*1024**2),b''):
            h.update(block);done+=len(block)
            if done>=next_notice:print(json.dumps({'verifying':entry['file'],'gib_read':round(done/1024**3,2)}),flush=True);next_notice+=2*1024**3
    assert h.hexdigest()==entry['sha256']
    verified.append({'file':entry['file'],'bytes':done,'sha256':h.hexdigest(),'seconds':time.monotonic()-start})
    print(json.dumps({'verified':entry['file'],'bytes':done}),flush=True)
result={'virtual_machines':records,'running_vm_count':0,'protected_files':verified,'protected_total_bytes':sum(v['bytes'] for v in verified),'original_three_metadata_unchanged':True,'authorized_resume_and_reset_record':'recovery-authorizations-used-01.json','passed':True}
with dest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==result
print(json.dumps({'passed':True,'saved_vms':len(records),'protected_files':len(verified),'protected_bytes':result['protected_total_bytes']}))
