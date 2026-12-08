"""Validate retained cohorts and summarize measured samples without overwriting."""
import csv
import hashlib
import json
import pathlib
import statistics

ROOT=pathlib.Path(__file__).resolve().parents[1]
FULL={
    'omarchy':['omarchy-native-full-a','omarchy-native-full-b'],
    'arch':['arch-native-full-a','arch-native-full-b'],
    'arch-agno':['arch-agno-native-full'],
}
BORE={'off':['omarchy-bore-off-a','omarchy-bore-off-c'],
      'on':['omarchy-bore-on-b','omarchy-bore-on-d']}
MODES=['compression','pageout','quota','ioscheduler']
METRICS={
    'cpu_mib_s':('cpu','mib_s',1),
    'parallel_mib_s':('cpu_parallel','mib_s',1),
    'first_touch_ms':('memory','fault_wall_s',1000),
    'memory_copy_mib_s':('memory','copy_mib_s',1),
    'fork_wait_us':('process','fork_wait_us',1),
    'thread_128_ms':('process','thread_start_join_s',1000),
    'pipe_roundtrip_us':('pipe','round_trip_us',1),
    'wake_median_ms':('scheduler','median_ms',1),
    'wake_p95_ms':('scheduler','p95_ms',1),
    'wake_p99_ms':('scheduler','p99_ms',1),
    'wake_samples':('scheduler','samples',1),
    'file_write_fsync_ms':('filesystem','write_fsync_s',1000),
    'file_direct_read_ms':('filesystem','direct_read_s',1000),
    'metadata_64_fsync_ms':('filesystem','metadata_create_fsync_s',1000),
    'snapshot_ms':('snapshot','snapshot_wall_s',1000),
}
raw=[]
audit=[]
loaded={}

def stats(values):
    assert values
    return {'n':len(values),'median':statistics.median(values),'min':min(values),'max':max(values),
            'mean':statistics.mean(values),'stdev':statistics.stdev(values) if len(values)>1 else 0,
            'values':values}

def load(label):
    if label in loaded:return loaded[label]
    file=ROOT/'evidence'/(label+'.json')
    outer=json.loads(file.read_text(encoding='utf8'))
    assert outer['exit_code']==0,label
    wrapper=json.loads(outer['stdout'])
    assert wrapper['exit_code']==0,label
    assert wrapper['original_cpu_masks']==wrapper['restored_cpu_masks'],label
    bench=wrapper['benchmark']
    samples=[x for x in bench['samples'] if not x['warmup']]
    assert len(samples)==5 and [x['index'] for x in samples]==[1,2,3,4,5],label
    assert bench['before']['python']=='3.11.18'
    assert bench['before']['sha256']=='1120f117d721b18a8600fd96b263e44544918e4ea5cc5d1066188a5c85cb44f7'
    assert len(outer['running_vms'])==1
    h=outer['host_samples']
    active=[x for x in h if x['monotonic_s']>=h[1]['monotonic_s']]
    host_cpu=[]
    for a,b in zip(active,active[1:]):
        dt=b['total_ticks']-a['total_ticks']
        if dt>0:host_cpu.append(100*(1-(b['idle_ticks']-a['idle_ticks'])/dt))
    audit.append({'label':label,'source_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
                  'kernel':bench['before']['kernel'],'script_sha256':bench['before']['sha256'],
                  'policy_sha256':bench.get('policy_sha256'),'host_baseline_cpu_percent':100*outer['host_idle_cpu_fraction'],
                  'host_active_cpu_percent':stats(host_cpu) if host_cpu else None,
                  'host_min_available_mib':min(x['memory_available_bytes'] for x in h)/1024**2,
                  'sample_count':len(samples),'masks_restored':True,
                  'before':bench['before'],'after':bench['after']})
    loaded[label]=(bench,samples)
    return bench,samples

def record(cohort,label,sample,metric,value):
    raw.append({'cohort':cohort,'block':label,'sample':sample,'metric':metric,'value':value})

summary={'full':{},'bore':{},'policies':{},'agentos':{},'audit':audit}
for cohort,labels in FULL.items():
    values={k:[] for k in METRICS}
    blocks={}
    for label in labels:
        bench,samples=load(label)
        block={}
        for metric,(group,key,factor) in METRICS.items():
            v=[s[group][key]*factor for s in samples]
            values[metric].extend(v)
            block[metric]=stats(v)
            for s,x in zip(samples,v):record(cohort,label,s['index'],metric,x)
        assert all(s['memory']['verified'] and s['filesystem']['verified'] and s['snapshot']['retained_original'] for s in samples)
        assert all(s['snapshot']['snapshot_readonly']=='ro=true' for s in samples)
        blocks[label]=block
    summary['full'][cohort]={'combined':{k:stats(v) for k,v in values.items()},'blocks':blocks}

for state,labels in BORE.items():
    values={k:[] for k in ['p99_ms','p95_ms','median_ms','samples','wall_s']}
    blocks={}
    for label in labels:
        bench,samples=load(label)
        assert bench['before']['settings']['kernel/sched_bore']==('0' if state=='off' else '1')
        assert bench['bore_restored']
        block={}
        for key in values:
            v=[s['scheduler'][key] for s in samples]
            values[key].extend(v)
            block[key]=stats(v)
            for s,x in zip(samples,v):record('bore-'+state,label,s['index'],key,x)
        blocks[label]=block
    summary['bore'][state]={'combined':{k:stats(v) for k,v in values.items()},'blocks':blocks}
    label='omarchy-cpu-bore-'+state
    _,samples=load(label)
    summary['bore'][state]['cpu_mib_s']=stats([s['cpu']['mib_s'] for s in samples])

for system in ['omarchy','arch']:
    summary['policies'][system]={}
    for mode in MODES:
        label=system+'-policy-final-'+mode
        _,samples=load(label)
        values={}
        for s in samples:
            entry=s[mode]
            if mode=='pageout':
                items=[('',entry)]
            elif mode=='ioscheduler':
                assert entry['restored']
                items=[(x['scheduler'],x) for x in entry['results']]
            else:
                discriminator='level' if mode=='compression' else 'quota_percent'
                items=[(str(x[discriminator]),x) for x in entry]
            for variant,item in items:
                for key,value in item.items():
                    if type(value) not in [int,float]:continue
                    metric=variant+'/'+key if variant else key
                    values.setdefault(metric,[]).append(value)
                    record(system+'-'+mode,label,s['index'],metric,value)
        summary['policies'][system][mode]={k:stats(v) for k,v in values.items()}

tasks=json.loads(json.loads((ROOT/'evidence/arch-agno-tasks-01.json').read_text())['stdout'])
assert len(tasks['records'])==16
for kind in ['cpu','memory','file','inspect']:
    rows=[r for r in tasks['records'] if r['kind']==kind and not r['warmup']]
    served=[json.loads(r['served']['content']) for r in rows]
    assert all(r['served']['status']=='COMPLETED' for r in tasks['records'])
    for r,s in zip(rows,served):
        for key in ['digest','checksum','verified','iterations','mib','touched_pages','bytes']:
            if key in r['direct']:assert r['direct'][key]==s[key]
    summary['agentos'][kind]={
        'direct_ms':stats([r['direct_call_wall_s']*1000 for r in rows]),
        'http_ms':stats([r['http_wall_s']*1000 for r in rows]),
        'executor_ms':stats([s['wall_seconds']*1000 for s in served]),
        'paired_extra_ms':stats([(r['http_wall_s']-r['direct_call_wall_s'])*1000 for r in rows]),
        'service_overhead_ms':stats([(r['http_wall_s']-s['wall_seconds'])*1000 for r,s in zip(rows,served)]),
    }
    for r,s in zip(rows,served):
        for key,value in [('direct_ms',r['direct_call_wall_s']*1000),('http_ms',r['http_wall_s']*1000),('executor_ms',s['wall_seconds']*1000)]:
            record('agno-'+kind,'arch-agno-tasks-01',r['index'],key,value)
summary['agentos']['workload_sha256']=tasks['workload_sha256']

targets=[ROOT/'analysis/matched-results-v1.json',ROOT/'analysis/matched-samples-v1.csv']
assert not any(p.exists() for p in targets),'Preserve existing analysis'
with targets[0].open('x',encoding='utf8') as out:json.dump(summary,out,ensure_ascii=False,indent=2)
with targets[1].open('x',encoding='utf8',newline='') as out:
    writer=csv.DictWriter(out,fieldnames=['cohort','block','sample','metric','value']);writer.writeheader();writer.writerows(raw)
assert json.loads(targets[0].read_text(encoding='utf8'))==summary
with targets[1].open(encoding='utf8',newline='') as source:assert len(list(csv.DictReader(source)))==len(raw)
print(json.dumps({'validated_blocks':len(audit),'measurement_rows':len(raw),
 'full':{c:{k:round(v['median'],4) for k,v in d['combined'].items()} for c,d in summary['full'].items()},
 'bore':{c:{k:round(v['median'],4) for k,v in d['combined'].items()} for c,d in summary['bore'].items()},
 'policy':summary['policies'],'agentos':summary['agentos']},ensure_ascii=False,indent=2))
