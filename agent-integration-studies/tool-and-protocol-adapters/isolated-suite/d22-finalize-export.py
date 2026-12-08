import sys,urllib.request,signal,zipfile,io,base64
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from lab import *
def read(name):return json.loads((ROOT/'evidence'/name).read_text())
checks={}
first=read('mcp-first-results.json');fixed=read('mcp-fixed-cline-result.json')
expected_tools=['read_test_log','check_test_config','write_test_summary']
checks['mcp_three_agents']=all(x['exit_code']==0 and [json.loads(t)['tool'] for t in x['tool_calls'].splitlines()]==expected_tools for x in first) and fixed['exit_code']==0 and fixed['tool_calls']==expected_tools
checks['shared_skill_bodies']=all(read('skill-load-'+a+'-result.json')['shared_skill_body_loaded'] for a in ['opencode','goose','cline'])
checks['shared_rules']=all(read('skill-load-'+a+'-result.json')['shared_rule_loaded'] for a in ['opencode','cline']) and read('goose-shared-rule-fixed-result.json')['rule_in_context']
i=read('install-cline-result.json');checks['empty_install_chain']=i['initial_check_exit']==1 and i['native_unsupported_exit']==1 and i['install_exit']==0 and i['provider_marker'] and i['final_check_exit']==0 and i['repeat_preserved_hash_and_mtime'] and i['menu_checked_exit']==0
checks['prompt_cline']=next(x for x in read('adapter-real-results.json') if x['agent']=='cline')['prompt_exact_in_request']
checks['prompt_opencode']=read('opencode-stdin-result.json')['exact_user_payload']
checks['prompt_goose']=read('goose-prompt-normalized-result.json')['original_payload_exact_before_runtime_context']
checks['native_crash_handoff']=all(read('crash-handoff-'+a+'-result.json')['exit_code']==0 and all(read('crash-handoff-'+a+'-result.json')['fields_received'].values()) for a in ['cline','goose'])
checks['fault_matrix_recovery_12']=len(read('fault-matrix-results.json'))==12 and all(x['recovery']['success'] for x in read('fault-matrix-results.json'))
checks['goose_task_fault_recovery_4']=len(read('goose-task-fault-results.json'))==4 and all(x['recovery']['success'] for x in read('goose-task-fault-results.json'))
checks['cline_deadline_recovery']=read('cline-deadline-result.json')['first']['status']=='aborted' and read('cline-deadline-result.json')['recovery']['success']
s=read('goose-scope-deadline-fixed-result.json');checks['scope_deadline_with_real_mcp']=bool(s['deadline_mcp_processes']) and not s['remaining_scope_pids'] and s['deadline_mcp_pids_gone'] and s['recovery_tools']==expected_tools and s['recovery_no_extension_error']
m=read('managed-agent-result.json');checks['agent_tool_cgroup_inheritance']=m['all_tools_same_cgroup'] and m['tool_calls']==expected_tools and m['tool_pids_gone'] and m['agent']['agent_pid_gone']
h=read('cline-scope-hub-result.json');checks['cline_background_boundary']=h['exit_code']==0 and h['same_hub_pids'] and h['hub_outside_foreground_scope'] and h['foreground_pid_gone']
cow=read('btrfs-cow-result.json');checks['btrfs_copy_on_write']=cow['source_sha256_before']==cow['source_sha256_after'] and cow['clone_sha256_after']!=cow['source_sha256_after'] and cow['only_clone_prefix_changed'] and cow['shared_extent_before']
checks['cpu_controller_readback']=all(x.get('exit_code')==0 and x['before']['cpu.max']==str(x['quota_percent']*1000)+' 100000' and x['before']['memory.max']=='134217728' for x in read('cpu-quota-results.json'))
clock=read('clock-calibration-result.json')['probe'];checks['cpu_independent_calibration']=.45<clock['cpu_ratio_raw']<.55 and clock['cpu_stat_delta']['nr_throttled']>0
checks['update_source_order']=read('update-chain-source-check.json')['snapshot_before_system_packages'] and read('update-chain-source-check-corrected.json')['covers_packages']
assert all(checks.values()),checks
summary={'environment':{'omarchy':'4.5.0-3','kernel':os.uname().release,'agents':{'opencode':'1.19.6','goose':'1.59.0','cline':'3.0.76'}},'checks':checks,'passed':sum(checks.values()),'total':len(checks),'method':'Real CLI programs, deterministic local model endpoints, isolated synthetic fixtures; system source and runtime inspection.'}
write(ROOT/'evidence/test-summary.json',json.dumps(summary,indent=2));print('TEST_SUMMARY',json.dumps(summary))
prior=read('pre-shutdown-integrity.json');closed=[]
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for filename in ['provider-ready.json','provider-ready-v2.json','provider-ready-v3.json']:
    info=read(filename);pid=info['pid'];proc=pathlib.Path('/proc')/str(pid)
    expected=next(x for x in prior['owned_processes'] if x['pid']==pid)
    assert proc.exists() and (proc/'cmdline').read_bytes().replace(b'\0',b' ').decode()==expected['command']
    assert (proc/'stat').read_text().rsplit(')',1)[1].split()[19]==expected['starttime']
    with opener.open(info['url']+'/__events',timeout=20) as response:events=json.load(response)
    assert all('status' in e for e in events),'Pending delayed request; inspect before shutdown'
    stats={'state_file':filename,'pid':pid,'request_count':len(events),'case_count':len({e['case'] for e in events})}
    with opener.open(info['url']+'/__stop',timeout=10) as response:stats['stop_response']=json.load(response)
    for _ in range(60):
        try:
            ended,_=os.waitpid(pid,os.WNOHANG)
            if ended:break
        except ChildProcessError:
            if not proc.exists() or not (proc/'cmdline').read_bytes():break
        time.sleep(.1)
    stats['exited']=not proc.exists() or not (proc/'cmdline').read_bytes();assert stats['exited'];closed.append(stats)
for expected in prior['owned_processes']:
    if '--cline-hub-daemon' not in expected['command']:continue
    pid=expected['pid'];proc=pathlib.Path('/proc')/str(pid)
    assert (proc/'cmdline').read_bytes().replace(b'\0',b' ').decode()==expected['command']
    assert (proc/'cwd').resolve()==ROOT/'cases/baseline-cline/work'
    assert (proc/'stat').read_text().rsplit(')',1)[1].split()[19]==expected['starttime']
    print('$ kill -TERM '+str(pid)+' # verified hub created by this experiment')
    os.kill(pid,signal.SIGTERM)
    for _ in range(60):
        if not proc.exists() or not (proc/'cmdline').read_bytes():break
        time.sleep(.1)
    exited=not proc.exists() or not (proc/'cmdline').read_bytes();assert exited
    closed.append({'pid':pid,'type':'owned_cline_hub','signal':'SIGTERM','exited':exited})
remaining=[]
for proc in pathlib.Path('/proc').iterdir():
    if not proc.name.isdigit():continue
    try:
        cmd=(proc/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
        if str(ROOT) in cmd:remaining.append({'pid':int(proc.name),'command':cmd})
    except (FileNotFoundError,PermissionError,ProcessLookupError):pass
before=read('before-hashes.json');unchanged={name:hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest()==value for name,value in before.items()}
integrity={'closed':closed,'remaining_owned_processes':remaining,'system_hashes_unchanged':unchanged,'all_system_hashes_unchanged':all(unchanged.values()),'original_cow_source_preserved':hashlib.sha256((ROOT/'cases/os-resource-cow/work/cow-source.bin').read_bytes()).hexdigest()==cow['source_sha256_before']}
write(ROOT/'evidence/final-integrity.json',json.dumps(integrity,indent=2));print('FINAL_INTEGRITY',json.dumps(integrity))
assert not remaining and all(unchanged.values()) and integrity['original_cow_source_preserved']
selected={};links=[]
for folder in ['originals','evidence','shared','os-sources']:
    for f in (ROOT/folder).rglob('*'):
        if f.is_file() and not f.is_symlink():selected[str(f.relative_to(ROOT))]=f
for f in ROOT.glob('*.py'):selected[f.name]=f
for f in (ROOT/'cases').rglob('*'):
    if f.is_symlink():links.append({'path':str(f.relative_to(ROOT)),'target':str(f.resolve())});continue
    if not f.is_file():continue
    relative=f.relative_to(ROOT)
    if any(x in relative.parts for x in ['packages','cache','caches','mise-cache','tmp','sessions']):continue
    if f.suffix in ['.json','.jsonl','.log','.yaml','.yml','.md','.patch','.py','.txt'] or f.name in ['cline','omarchy-agent','omarchy-default-agent','lab-install-cline','coredumpctl','agent']:
        selected[str(relative)]=f
buffer=io.BytesIO();manifest=[]
with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
    for name,file in sorted(selected.items()):
        data=file.read_bytes();name=name.replace('\\','/')
        manifest.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()});archive.writestr(name,data)
    archive.writestr('export-manifest.json',json.dumps(manifest,indent=2))
    archive.writestr('export-symlinks.json',json.dumps(links,indent=2))
data=buffer.getvalue();write(ROOT/'evidence-export.zip',data)
print('EXPORT_FILE_COUNT',len(manifest));print('EXPORT_SHA256',hashlib.sha256(data).hexdigest());print('EXPORT_BYTES',len(data))
if len(data)<=5*1024*1024:print('EXPORT_BASE64',base64.b64encode(data).decode())
else:print('EXPORT_CHUNKS_REQUIRED',(len(data)+3*1024*1024-1)//(3*1024*1024))
