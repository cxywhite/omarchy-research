from pathlib import Path
import ast, hashlib, json, re, urllib.request

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT.parents[1]/'2026-12-03/omarchy-system-attribution'
S=OLD/'tmp/sources'
assert S.exists()
selected={
 'omarchy':['etc/systemd/user/session.slice.d/10-omarchy.conf','etc/systemd/user/app-models.slice','etc/systemd/oomd.conf.d/10-omarchy.conf','default/systemd/user/app.slice.d/10-oomd.conf','etc/sysctl.d/99-omarchy-sysctl.conf','default/systemd/zram-generator.conf.d/90-omarchy.conf','etc/udev/rules.d/60-omarchy-io-scheduler.rules','bin/omarchy-apply-high-memory','bin/omarchy-update','bin/omarchy-snapshot'],
 'arch-linux-package':['PKGBUILD','config.x86_64','.SRCINFO'],
 'linux':['kernel/sched/fair.c','kernel/cgroup/pids.c','fs/btrfs/reflink.c','Documentation/admin-guide/cgroup-v2.rst'],
 'aios':['aios/scheduler/rr_scheduler.py','aios/scheduler/base.py','aios/scheduler/fifo_scheduler.py','aios/syscall/__init__.py','aios/syscall/syscall.py','aios/memory/manager.py','aios/memory/note.py','aios/storage/filesystem/lsfs.py'],
 'agno':['libs/agno/agno/run/concurrency.py','libs/agno/agno/os/app.py'],
 'omarchy-local-ai':['agent_local.py'],
 'systemd':['man/systemd.resource-control.xml','man/systemd.exec.xml'],
}
kernel='omarchy-packages/pkgbuilds/linux-omarchy'
patchnames=['PKGBUILD','config.x86_64','0010-archlinux-base.patch','0110-bore-7.0.1.patch','0150-adios-3.3.0r2.patch','0146-sched-fair-revert-default-cgroup-mode-concur.patch','0147-sched-fair-reweight-current-task-at-enqueue.patch','0151-sched-eevdf-fix-vprot-across-reweighting.patch','0152-sched-fair-reweight-current-task-only-for-a-common-cgroup.patch','0153-sched-fair-reweight-current-task-at-dequeue-and-weight-change.patch','0154-sched-fair-limit-positive-lag-of-delayed-wakeup.patch','0302-btrfs-zstd-decompress-direct-to-page.patch']
series=json.loads((OLD/'evidence/scenario-comparison-revision/kernel-series-check.json').read_text())['selected_series']
selected[kernel]=patchnames+series
for label in ['linux-7.3.6','linux-7.3.6-extra','linux-7.3.6-fork','patch-provenance']:
 selected[label]=[p.relative_to(S/label).as_posix() for p in (S/label).rglob('*') if p.is_file()]
selected['bore']=['patches/testing/0001-linux7.3-rc2-bore-7.0.1.patch']
selected['adios']=['patches/stable/0001-linux7.3-rc1-ADIOS-3.3.0r3.patch']
records=[];expected={}
for name in ['local-source-manifest.json','downloaded-source-manifest.json','extended-source-manifest.json','arch-completion-manifest.json','comparison-baseline-manifest.json']:
 data=json.loads((OLD/'tmp'/name).read_text(encoding='utf-8-sig'))
 def walk(obj):
  if isinstance(obj,dict):
   if obj.get('sha256') and obj.get('url'):expected[obj['sha256']]=obj['url']
   for v in obj.values():walk(v)
  elif isinstance(obj,list):
   for v in obj:walk(v)
 walk(data)
for group,names in selected.items():
 for name in names:
  src=S/group/name
  if not src.is_file():
   records.append({'source':group+'/'+name,'status':'missing'});continue
  raw=src.read_bytes();h=hashlib.sha256(raw).hexdigest()
  dst=ROOT/'sources'/group/name;dst.parent.mkdir(parents=True,exist_ok=True)
  with dst.open('xb') as f:f.write(raw)
  assert dst.read_bytes()==raw
  records.append({'source':group+'/'+name,'sha256':h,'bytes':len(raw),'public_url':expected.get(h),'status':'copied-verified'})

# Fill one missing same-version scheduling baseline from its fixed primary source.
url='https://raw.githubusercontent.com/gregkh/linux/1a0388846138eda9f6eb4258ff227a223afc2f52/kernel/sched/fair.c'
try:
 raw=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Omarchy-source-comparison'}),timeout=15).read()
 assert b'enqueue_task_fair' in raw and len(raw)>100000
 dst=ROOT/'sources/linux-7.3.6/kernel/sched/fair.c';dst.parent.mkdir(parents=True,exist_ok=True)
 with dst.open('xb') as f:f.write(raw)
 records.append({'source':'linux-7.3.6/kernel/sched/fair.c','sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'public_url':url.replace('raw.githubusercontent.com','github.com').replace('/1a038','/blob/1a038'),'status':'downloaded-fixed-source'})
except Exception as e:records.append({'source':'linux-7.3.6/kernel/sched/fair.c','status':'fetch-error','error':str(e)})

def config(p):
 d={}
 for line in p.read_text().splitlines():
  if line.startswith('CONFIG_'):k,v=line.split('=',1);d[k]=v
  elif re.fullmatch(r'# CONFIG_\w+ is not set',line):d[line.split()[1]]='n'
 return d
a=config(ROOT/'sources/arch-linux-package/config.x86_64');b=config(ROOT/'sources'/kernel/'config.x86_64')
diff=[{'symbol':k,'arch':a.get(k),'omarchy':b.get(k)} for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
with (ROOT/'evidence/kernel-config-diff.json').open('x') as f:json.dump(diff,f,indent=2)
with (ROOT/'sources/source-manifest.json').open('x') as f:json.dump(records,f,indent=2)
for name in ['kernel-series-check.json','verified-patch-provenance.json','source-analysis-results.json','arch-release-verification.json']:
 raw=(OLD/'evidence/scenario-comparison-revision'/name).read_bytes()
 with (ROOT/'evidence'/('prior-'+name)).open('xb') as f:f.write(raw)

# Preserve the exact original C arithmetic used by BORE for a compiled function test.
patch=(ROOT/'sources'/kernel/'0110-bore-7.0.1.patch').read_text()
adds='\n'.join(x[1:] for x in patch.splitlines() if x.startswith('+') and not x.startswith('+++'))
functions=[]
for name in ['log2p1_u64_u32fp','calc_burst_penalty']:
 m=re.search(r'static inline[^\n]+\b'+name+r'\([^\n]+\) \{',adds)
 assert m
 start=m.start();i=adds.index('{',start);depth=1;j=i+1
 while depth:
  depth+=(adds[j]=='{')-(adds[j]=='}');j+=1
 functions.append(adds[start:j])
c='#include <stdint.h>\n#include <stdio.h>\ntypedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64; typedef int32_t s32;\n#define unlikely(x) (x)\n#define MAX_BURST_PENALTY ((40U << 8) - 1)\nu8 sched_burst_penalty_offset=24; unsigned int sched_burst_penalty_scale=1536;\n'+'\n'.join(functions)+'\nint main(void){u64 v[]={1000000,4000000,16000000,64000000,256000000,1024000000};for(int i=0;i<6;i++)printf("%llu %u\\n",(unsigned long long)v[i],calc_burst_penalty(v[i]));return 0;}\n'
with (ROOT/'sources/bore-function-fixture.c').open('x') as f:f.write(c)
print(json.dumps({'sources':len(records),'config_differences':len(diff),'missing':[x for x in records if x['status'] in ['missing','fetch-error']],'fixed_baseline':records[-1]},indent=2))
