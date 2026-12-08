"""Prepare bounded guest experiments, retaining originals and every fixture."""
from pathlib import Path
import ast, base64, hashlib, json

ROOT = Path(__file__).resolve().parents[1]
sources = {}
records = []
def select(key, rel, fragment=None):
    p = ROOT / 'sources' / rel
    raw = p.read_bytes()
    full = raw.decode()
    selected = fragment(full) if fragment else full
    sources[key] = base64.b64encode(selected.encode()).decode()
    records.append({'key': key, 'source': rel, 'source_sha256': hashlib.sha256(raw).hexdigest(),
                    'selected_sha256': hashlib.sha256(selected.encode()).hexdigest(),
                    'selected_bytes': len(selected.encode())})

select('update', 'omarchy/bin/omarchy-update',
       lambda s: s[s.index('\nomarchy-update-requires-free-space\n')+1:])
select('boot', 'omarchy/bin/omarchy-boot-sync',
       lambda s: s[s.index('cmdline_with_subvol() {'):s.index('\ncmdline_without() {')])
select('model_service', 'omarchy/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf')
select('model_slice', 'omarchy/etc/systemd/user/app-models.slice')
def model_functions(s):
    names = {'LocalError','fits','pick_variant','gpu_memory_ceiling_gib','gpu_rank','gpu_pages_limit'}
    selected = []
    for n in ast.parse(s).body:
        if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names:
            selected.append(ast.get_source_segment(s,n))
        elif isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in {'RESERVE_GIB','INTEL_MEMORY_SHARE'} for t in n.targets):
            ast.literal_eval(n.value)
            selected.append(ast.get_source_segment(s,n))
    return '\n\n'.join(selected)+'\n'
select('models','omarchy-local-ai/agent_local.py',model_functions)

body = r'''
from pathlib import Path
import base64, configparser, errno, fcntl, hashlib, json, os, random, shutil, struct, subprocess, sys, time, traceback

BASE=Path(__file__).resolve().parent
FIX=BASE/'supplement-fixtures-v1'
RESULTS=[]
def call(args,timeout=12,**kwargs):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout,**kwargs)
    return {'rc':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}
def emit(name,**fields):
    row={'test':name,**fields};RESULTS.append(row);print(json.dumps(row),flush=True);return row
def source(key):return base64.b64decode(SOURCE_B64[key]).decode()
def write_new(path,data):
    with path.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
def cgdir():
    line=next(x for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0::'))
    return Path('/sys/fs/cgroup')/line[3:].lstrip('/')
def cgread():
    d=cgdir();return {n:(d/n).read_text().strip() for n in ['cpu.weight','memory.max','memory.swap.max','pids.max'] if (d/n).exists()}

if len(sys.argv)>1 and sys.argv[1]=='policy-worker':
    info={'nice':os.getpriority(os.PRIO_PROCESS,0),'oom_score_adj':int(Path('/proc/self/oom_score_adj').read_text()),
          'ionice':call(['ionice','-p',str(os.getpid())]),'cgroup':cgread(),
          'outside_app_slice':'/app.slice/' not in str(cgdir())}
    print(json.dumps(info),flush=True)
    sys.exit(0)

FIX.mkdir(exist_ok=False)
start_epoch=int(time.time())
available=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))
if available<512*1024 or shutil.disk_usage(FIX).free<256*1024*1024:
    raise RuntimeError('Insufficient free resources for bounded fixtures')
emit('preflight',kernel=call(['uname','-r']),tools={n:bool(shutil.which(n)) for n in ['btrfs','ionice','systemd-run','filefrag','compsize']},
     memory_available_kib=available,root_filesystem=call(['findmnt','-n','-o','FSTYPE,FSROOT','/']),
     home_filesystem=call(['findmnt','-n','-o','FSTYPE,FSROOT','-T','/home']),
     boot_indicators={n:Path(n).exists() for n in ['/boot/limine.conf','/boot/loader','/efi/loader','/var/lib/omarchy/boot']})

def snapshot_test():
    root=FIX/'snapshot';root.mkdir()
    live=root/'live';ro=root/'saved-readonly';restored=root/'recovered'
    steps=[]
    for args in [['btrfs','subvolume','create',str(live)],['btrfs','subvolume','create',str(live/'personal')]]:
        x=call(args);steps.append(x)
        if x['rc']:return emit('btrfs-real-snapshot',passed=False,phase='create',steps=steps)
    version1=b'application-version=1\n'+b'A'*65536
    version2=b'application-version=2\n'+b'B'*65536
    write_new(live/'application.conf',version1)
    write_new(live/'personal'/'note.txt',b'personal-data-1\n')
    x=call(['btrfs','subvolume','snapshot','-r',str(live),str(ro)]);steps.append(x)
    if x['rc']:return emit('btrfs-real-snapshot',passed=False,phase='snapshot',steps=steps)
    with (live/'application.conf').open('r+b') as f:f.write(version2);f.flush();os.fsync(f.fileno())
    write_new(live/'added-after-snapshot.txt',b'new-state\n')
    write_new(live/'personal'/'later-note.txt',b'personal-data-2\n')
    ro_errno=None
    try:write_new(ro/'readonly-write-probe.txt',b'test\n')
    except OSError as e:ro_errno=e.errno
    x=call(['btrfs','subvolume','snapshot',str(ro),str(restored)]);steps.append(x)
    if x['rc']:return emit('btrfs-real-snapshot',passed=False,phase='recover-copy',steps=steps)
    write_new(restored/'independent-recovery-note.txt',b'recovered-copy-is-writable\n')
    checks={'snapshot_kept_v1':(ro/'application.conf').read_bytes()==version1,
            'live_kept_v2':(live/'application.conf').read_bytes()==version2,
            'recovered_v1':(restored/'application.conf').read_bytes()==version1,
            'post_snapshot_file_absent':not (ro/'added-after-snapshot.txt').exists(),
            'readonly_rejects_write':ro_errno==errno.EROFS,
            'nested_subvolume_not_copied':not (ro/'personal'/'note.txt').exists(),
            'original_nested_data_present':(live/'personal'/'note.txt').read_bytes()==b'personal-data-1\n' and (live/'personal'/'later-note.txt').exists(),
            'recovery_write_is_independent':not (live/'independent-recovery-note.txt').exists() and not (ro/'independent-recovery-note.txt').exists()}
    emit('btrfs-real-snapshot',passed=all(checks.values()),checks=checks,readonly_errno=ro_errno,
         readonly_property=call(['btrfs','property','get','-ts',str(ro),'ro']),
         nested_snapshot_entries=[p.name for p in (ro/'personal').iterdir()],
         content_sha256={k:hashlib.sha256((p/'application.conf').read_bytes()).hexdigest() for k,p in [('live',live),('saved',ro),('recovered',restored)]},steps=steps)

def compression_test():
    root=FIX/'compression';root.mkdir()
    rng=random.Random(20261204)
    block=bytes(rng.randrange(256) for _ in range(4096));payload=block*2048
    positions=[(0,1),(4095,3),(4096,4096),(65535,8193),(131071,4098),(len(payload)-8193,8193)]
    positions += [(rng.randrange(len(payload)-16384),rng.randrange(1,16384)) for _ in range(32)]
    rows=[]
    for name,property_value in [('zstd','zstd'),('plain','none')]:
        p=root/(name+'.bin')
        with p.open('xb'):pass
        prop=call(['btrfs','property','set',str(p),'compression',property_value])
        if prop['rc']:
            rows.append({'mode':name,'property':prop,'passed':False});continue
        with p.open('r+b') as f:f.write(payload);f.flush();os.fsync(f.fileno())
        with p.open('rb') as f:
            # Drop only this fixture's clean cached pages, never system-wide caches.
            os.posix_fadvise(f.fileno(),0,0,os.POSIX_FADV_DONTNEED)
            checks=[os.pread(f.fileno(),n,off)==payload[off:off+n] for off,n in positions]
        st=p.stat()
        rows.append({'mode':name,'logical_bytes':st.st_size,'allocated_bytes':st.st_blocks*512,
                     'property':call(['btrfs','property','get',str(p),'compression']),
                     'hash_matches':hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256(payload).digest(),
                     'range_checks':len(checks),'range_checks_passed':sum(checks),
                     'filefrag':call(['filefrag','-v',str(p)]),'passed':all(checks)})
    good=len(rows)==2 and all(x['passed'] and x.get('hash_matches') for x in rows)
    emit('btrfs-compressed-range-reads',passed=good,rows=rows)

def policy_test():
    service=configparser.ConfigParser();service.read_string(source('model_service'))
    sl=configparser.ConfigParser();sl.read_string(source('model_slice'))
    props={k:service['Service'][k] for k in ['Nice','IOSchedulingClass','IOSchedulingPriority','OOMScoreAdjust']}
    props['CPUWeight']=sl['Slice']['CPUWeight']
    for label,p in [('baseline',{}),('omarchy-model-policy',props)]:
        unit='omr3-policy-'+str(os.getpid())+'-'+label
        args=['systemd-run','--user','--quiet','--wait','--pipe','--unit='+unit,'--slice=omarchy-research.slice',
              '-p','RuntimeMaxSec=15','-p','MemoryMax=96M','-p','MemorySwapMax=0','-p','TasksMax=16']
        for k,v in p.items():args+=['-p',k+'='+v]
        args+=['python3','-B',str(Path(__file__).resolve()),'policy-worker']
        x=call(args,timeout=20)
        data=json.loads(x['stdout']) if x['rc']==0 else None
        good=bool(data and data['outside_app_slice'])
        if data and label=='omarchy-model-policy':
            good=good and data['nice']==10 and data['oom_score_adj']==500 and data['cgroup']['cpu.weight']=='20' and 'best-effort: prio 7' in data['ionice']['stdout']
        emit('actual-process-policy',case=label,properties=p,actual=data,command=x,passed=good)

def update_test():
    flow=source('update')
    # Only the reviewed main control flow is executed. All external steps are local doubles.
    assert '\nsudo ' not in flow and '\nrm ' not in flow
    root=FIX/'update-flow';root.mkdir();(root/'bin').mkdir()
    restart=root/'bin'/'omarchy-update-restart'
    write_new(restart,b'#!/bin/bash\nprintf "EVENT:restart %s\\n" "$*"\n')
    restart.chmod(0o700)
    functions=r"""
set -e
event() { printf 'EVENT:%s\n' "$*"; }
authorize_update() { event authorize; }
end_update_authorization() { event authorization-end; }
omarchy-update-requires-free-space() { event free-space; }
omarchy-update-confirm() { return 0; }
omarchy-update-pkg-prune() { event cache-prune-double; }
omarchy-snapshot() { event snapshot; return "$SNAPSHOT_RC"; }
omarchy-i18n() { printf 'MESSAGE:%s\n' "$1"; }
omarchy-update-stay-awake() { event "stay-awake $*"; }
omarchy-update-dev() { event development; }
omarchy-update-keyring() { event keyring; }
omarchy-update-system-pkgs() { event system-packages; return "$PACKAGES_RC"; }
omarchy-migrate() { event "migrate $*"; }
omarchy-restart-shell() { event shell-restart; }
omarchy-update-orphan-pkgs() { event orphan-double; }
omarchy-update-analyze-logs() { event analyze; }
omarchy-done() { event done; }
omarchy-shell() { event shell-status; }
omarchy-update-restart() { event "restart $*"; }
omarchy-hook() { event post-hook; }
omarchy-update-mise() { event mise; return "$MISE_RC"; }
omarchy-update-aur-pkgs() { event aur; }
omarchy-update-boot() { event boot-verify; return "$BOOT_RC"; }
update_log_start=0
"""
    for label,snap,pkgs,boot,mise in [('success',0,0,0,0),('snapshot-fails',1,0,0,0),('snapshot-absent',127,0,0,0),('package-fails',0,42,0,0),('boot-fails',0,0,1,0),('optional-mise-fails',0,0,0,1)]:
        env=dict(os.environ,OMARCHY_PATH=str(root),SNAPSHOT_RC=str(snap),PACKAGES_RC=str(pkgs),BOOT_RC=str(boot),MISE_RC=str(mise))
        x=call(['/bin/bash','--noprofile','--norc','-s','--','-y'],input=functions+flow,env=env)
        events=[s[6:] for s in x['stdout'].splitlines() if s.startswith('EVENT:')]
        reboot='restart --reboot-only' in events
        pkg='system-packages' in events
        migrations='migrate ' in events
        passed=x['rc']==(42 if pkgs else 1 if boot else 0) and reboot==(not pkgs and not boot)
        passed=passed and (not pkg or events.index('snapshot')<events.index('system-packages'))
        if pkgs:passed=passed and not migrations and 'boot-verify' not in events
        if snap==1:passed=passed and 'update.noSnapshot' in x['stderr']
        if snap==127:passed=passed and 'update.noSnapshot' not in x['stderr']
        emit('omarchy-update-fault-injection',case=label,input_rc={'snapshot':snap,'packages':pkgs,'boot':boot,'mise':mise},events=events,
             result_rc=x['rc'],warnings=x['stderr'],reboot_prompt_reached=reboot,passed=passed)

def boot_test():
    fn='die() { echo "$*" >&2; exit 1; }\n'+source('boot')+'\ncmdline_with_subvol "$1" "$2"\n'
    for label,cmdline,expected in [
       ('normal','quiet rootflags=subvol=@,compress=zstd:3 rw','quiet rootflags=subvol=@/.snapshots/7/snapshot,compress=zstd:3 rw'),
       ('preserve-options','rootflags=compress=zstd:3,subvol=@,ssd quiet','rootflags=compress=zstd:3,subvol=@/.snapshots/7/snapshot,ssd quiet'),
       ('ambiguous-subvolid','quiet rootflags=subvol=@,subvolid=256',None),
       ('missing-subvol','quiet rootflags=compress=zstd:3',None)]:
        x=call(['/bin/bash','--noprofile','--norc','-c',fn,'fixture',cmdline,'@/.snapshots/7/snapshot'])
        passed=(x['rc']==0 and x['stdout']==expected) if expected is not None else x['rc']!=0
        emit('omarchy-snapshot-cmdline',case=label,input=cmdline,actual=x,passed=passed)

def model_test():
    ns={'os':os};exec(compile(source('models'),'original-selected-omarchy-functions','exec'),ns)
    for ram in [16,32,64]:
        outputs={vendor:ns['gpu_memory_ceiling_gib']({'vendor':vendor,'unified':unified,'memory_gib':4},ram)
                 for vendor,unified in [('amd',True),('intel',True),('nvidia',False)]}
        expected={16:{'amd':8,'intel':8,'nvidia':4},32:{'amd':24,'intel':24,'nvidia':4},64:{'amd':56,'intel':48,'nvidia':4}}[ram]
        emit('omarchy-gpu-capacity-rules',ram_gib=ram,initial_gpu_gib=4,actual=outputs,passed=outputs==expected)
    recipe={'variant':[{'ctx':65536,'peak_ram_gib':40,'peak_gpu_gib':16},{'ctx':32768,'peak_ram_gib':20,'peak_gpu_gib':12}]}
    cases=[('auto-fallback',None,16,32768),('explicit-too-large',65536,16,None),('gpu-too-small',None,8,None)]
    for label,ctx,gpu,expected in cases:
        v,reason=ns['pick_variant'](recipe,{'ram_gib':32},{'memory_gib':gpu},ctx)
        actual=v['ctx'] if v else None
        emit('omarchy-model-selection-edge',case=label,requested_context=ctx,gpu_gib=gpu,actual_context=actual,reason=reason,passed=actual==expected)
    try:ns['pick_variant'](recipe,{'ram_gib':64},{'memory_gib':16},8192)
    except ns['LocalError'] as e:emit('omarchy-model-selection-edge',case='unknown-explicit-context',error=str(e),passed=True)
    else:emit('omarchy-model-selection-edge',case='unknown-explicit-context',passed=False)

for test in [snapshot_test,compression_test,policy_test,update_test,boot_test,model_test]:
    try:test()
    except Exception as e:
        emit('suite-error',suite=test.__name__,passed=False,error=str(e),trace=traceback.format_exc())
        break

final={'test_units':call(['systemctl','--user','list-units','--type=service','--state=running','--no-legend','omr3-*']),
       'research_slice':call(['systemctl','--user','show','omarchy-research.slice','-p','TasksCurrent','-p','MemoryCurrent']),
       'oomd_since_start':call(['journalctl','-u','systemd-oomd','--since','@'+str(start_epoch),'--no-pager','-o','cat'])}
emit('postflight',actual=final)
with (FIX/'results.json').open('x') as f:json.dump(RESULTS,f,indent=2)
checks=[r for r in RESULTS if 'passed' in r]
print(json.dumps({'supplement_tests':len(checks),'passed':sum(bool(r['passed']) for r in checks),'all_passed':all(r['passed'] for r in checks)}),flush=True)
print('SUPPLEMENT_SUITE_COMPLETE',flush=True)
'''

code='SOURCE_B64='+repr(sources)+'\n'+body
compile(code,'guest-supplement-tests-v1.py','exec')
out=ROOT/'scripts/guest-supplement-tests-v1.py'
with out.open('x',encoding='utf-8',newline='\n') as f:f.write(code)
assert out.read_text(encoding='utf-8')==code
manifest=ROOT/'validation/supplement-source-selection-v1.json'
with manifest.open('x',encoding='utf-8') as f:json.dump(records,f,indent=2)
assert json.loads(manifest.read_text())==records
print(json.dumps({'script':out.name,'bytes':out.stat().st_size,'original_sources':len(records)}))
