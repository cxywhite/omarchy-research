"""Read back publication, controlled variables, retained disks and saved VM states."""
import ast
import csv
import hashlib
import json
import pathlib
import re
import subprocess

LAB=pathlib.Path(__file__).resolve().parents[1]
WORKSPACE=LAB.parents[1]
REPORT=WORKSPACE/'deliverables/2026-12-04/system-comparison'
target=LAB/'validation/completion-v1.json'
assert not target.exists()
summary=json.loads((LAB/'analysis/matched-results-v1.json').read_text(encoding='utf8'))
publication=json.loads((REPORT/'validation/content-v3-matched-experiments.json').read_text(encoding='utf8'))
assert len(summary['audit'])==19
assert sum(x['sample_count'] for x in summary['audit'])==95
assert hashlib.sha256((REPORT/'drafts/system-report-content-v2.md').read_bytes()).hexdigest()==publication['source_sha256']
for name,digest in publication['outputs'].items():
    assert hashlib.sha256((WORKSPACE/name).read_bytes()).hexdigest()==digest,name

hardware_keys=['memory','cpus','cpuexecutioncap','vmprocpriority','cpu-profile','firmware','chipset',
               'effparavirtprovider','graphicscontroller','vram','accelerate3d','storagecontrollertype0','nictype1','nic1']
hardware_reference=None
policy_hashes=set()
for audit in summary['audit']:
    file=LAB/'evidence'/(audit['label']+'.json')
    assert hashlib.sha256(file.read_bytes()).hexdigest()==audit['source_sha256']
    outer=json.loads(file.read_text(encoding='utf8'))
    wrapper=json.loads(outer['stdout'])
    bench=wrapper['benchmark']
    h=dict(line.split('=',1) for line in outer['hardware'].splitlines() if '=' in line)
    selected={k:h[k] for k in hardware_keys}
    if hardware_reference is None:hardware_reference=selected
    assert selected==hardware_reference
    assert all('127.0.0.1' in v for k,v in h.items() if k.startswith('Forwarding'))
    assert wrapper['original_cpu_masks']==wrapper['restored_cpu_masks']
    assert audit['host_baseline_cpu_percent']<=20 and audit['host_min_available_mib']>=1024
    controls=bench['after']['controls']
    assert controls['memory.max']=='805306368'
    assert 'oom_kill 0' in controls['memory.events']
    if bench.get('policy_sha256'):policy_hashes.add(bench['policy_sha256'])
assert len(policy_hashes)==1

runtime=[]
for name in ['omarchy-native-runtime-01','arch-native-runtime-01']:
    runtime.append(json.loads(json.loads((LAB/'evidence'/(name+'.json')).read_text(encoding='utf8'))['stdout']))
assert runtime[0]==runtime[1] and runtime[0]['byte_verification']
with (LAB/'analysis/matched-samples-v1.csv').open(encoding='utf8',newline='') as source:
    measured_rows=len(list(csv.DictReader(source)))
assert measured_rows==971
with (LAB/'analysis/compressed-extents-v1.csv').open(encoding='utf8',newline='') as source:
    compressed=list(csv.DictReader(source))
assert len(compressed)==24
assert all(r['encoded_extent_bytes']=='262144' and r['compressed_extents']=='32' for r in compressed)

report=(REPORT/'drafts/system-report-content-v3.md').read_text(encoding='utf8')
assert '\ufffd' not in report
assert '29.2%' in report and '355.10' in report and '251.27' in report
assert all(report.count('### '+heading)==1 for heading in ['2.4 同条件实测','4.4 同条件实测','5.6 同条件实测','6.4 同条件实测','7.5 同条件实测'])
assert report.count('```')%2==0
assert not re.search(r'(?<![A-Za-z])[A-Za-z]:[\\/]|host-user|\bwt@|arch-lab-ed25519|session-0[12]|crossagent-|crossbench-',report)
for index in [WORKSPACE/'deliverables/2026-12-04/README.md',REPORT/'README.md']:
    content=index.read_text(encoding='utf8')
    assert '\ufffd' not in content and 'system-report-content-v3.md' in content
    for link in re.findall(r'\]\(([^)]+)\)',content):
        if '://' not in link:assert (index.parent/link.split('#',1)[0]).exists(),link
for name in ['publish-matched-results.py','analyze-matched-results.py','audit-compressed-extents.py','save-and-resume-lab.py','prepare-agno-service.py','prepare-guest-volume.py']:
    ast.parse((LAB/'scripts'/name).read_text(encoding='utf8'))

vbox=r'D:\App\VirtualBox\VBoxManage.exe'
def run(args):return subprocess.run([vbox]+args,capture_output=True,text=True,check=True,timeout=20).stdout
assert not run(['list','runningvms']).strip()
states={}
for label,name in [('original','Omarchy'),('omarchy-experiment','Omarchy-Resume-Comparison-20261204'),('arch-experiment','Arch-Matched-Comparison-20261204')]:
    info=run(['showvminfo',name,'--machinereadable'])
    fields=dict(line.split('=',1) for line in info.splitlines() if '=' in line)
    assert fields['VMState']=='"saved"'
    states[label]='saved'
retained=[]
for name in ['arch-test-volume.vdi','omarchy-test-volume.vdi','arch-policy-volume-v1.vdi','omarchy-policy-volume-v1.vdi','historical-arch-reference.vdi']:
    p=LAB/'machines'/name
    assert p.is_file() and p.stat().st_size>0
    retained.append({'name':name,'bytes':p.stat().st_size})
agent=json.loads(json.loads((LAB/'evidence/arch-agno-completion-audit.json').read_text(encoding='utf8'))['stdout'])
assert 'ActiveState=inactive' in agent['after']['stdout']
assert 'MainPID=0' in agent['after']['stdout']
db=next(d for d in agent['databases'] if d['session']=='01')
assert db['integrity']=='ok' and db['tables']['agno_runs']['rows']==16 and db['tables']['agno_sessions']['rows']==16

record={'validation':'passed','benchmark_blocks':19,'measured_rounds':95,'metric_rows':measured_rows,
        'application_workflow_runs':16,'compressed_files_including_warmup':24,
        'hardware_matched':hardware_reference,'runtime_matched':runtime[0],
        'policy_code_sha256':next(iter(policy_hashes)),'source_draft_preserved':True,
        'publication_hashes_verified':True,'privacy_scan':'passed','local_navigation_links':'passed',
        'benchmark_memory_oom_kills':0,'loopback_only_vm_forwarding':True,
        'running_vms':0,'vm_states':states,'agentos_exited_normally':True,'retained_disks':retained,
        'word_documents_modified':False,
        'actions_not_performed':['file deletion','disk formatting','kernel upgrade','shutdown','reboot']}
with target.open('x',encoding='utf8') as output:json.dump(record,output,ensure_ascii=False,indent=2)
assert json.loads(target.read_text(encoding='utf8'))==record
print(json.dumps({k:record[k] for k in ['validation','benchmark_blocks','measured_rounds','metric_rows','application_workflow_runs','compressed_files_including_warmup','source_draft_preserved','privacy_scan','local_navigation_links','running_vms','vm_states','agentos_exited_normally','word_documents_modified']},indent=2))
