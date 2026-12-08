"""Validate tree observations, model assets and final counts; write a new internal index."""
import hashlib, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
dest = ROOT/'validation/supporting-evidence-final-01.json'
assert not dest.exists()
def load(p): return json.loads((ROOT/p).read_text(encoding='utf-8'))
assets = load('sources/pinned-llama-measurement-semantics.json')['asset_match']
assert assets['arch4g'] == assets['omarchy4g']
trees = []
for machine, expected in [('arch4g', 10), ('omarchy4g', 13)]:
    path = f'evidence/cs-tree-{machine}-01.json'
    d = load(path); assert d['exit_code'] == 0
    b = json.loads(d['stdout']); assert b['passed']
    assert len(b['results']) == expected
    counts = {'direct': 0, 'requests': 0, 'server_identity': 0, 'omarchy_launcher': 0}
    for key, value in b['results'].items():
        if 'parent' in value:
            parent = value['parent']; children = value['children']; assert len(children) == 2
            assert all(c['ppid'] == parent['pid'] and c['cgroup'] == parent['cgroup'] for c in children)
            counts['direct'] += 1
            if '-omarchy-' in key:
                assert '/app.slice/' in parent['cgroup'] and parent['cgroup'].endswith('.scope')
                counts['omarchy_launcher'] += 1
        elif 'caller' in value:
            executor = value['executor']['parent']
            assert value['caller']['cgroup'] != executor['cgroup']
            assert all(c['cgroup'] == executor['cgroup'] and c['ppid'] == executor['pid'] for c in value['executor']['children'])
            counts['requests'] += 1
        else:
            assert 'service_identity' in value; counts['server_identity'] += 1
    assert counts['requests'] == 3 and counts['server_identity'] == 1
    trees.append({'machine':machine, 'counts':counts, 'source':path, 'sha256':hashlib.sha256((ROOT/path).read_bytes()).hexdigest()})
community = load('analysis/paired-community-final-01/rounds.json')
models = load('analysis/paired-model-final-01/rounds.json')
throughput = load('analysis/paired-throughput-final-01/rounds.json')
idle = load('analysis/paired-idle-final-01/rounds.json')
bench_keys=['build_commit','build_number','cpu_info','gpu_info','backends','model_filename','model_size','model_n_params','n_batch','n_ubatch','cpu_mask','cpu_strict','poll','type_k','type_v','n_gpu_layers','flash_attn','devices','load_mode','lazy_mode','n_depth']
bench_reference=None
model_admission=[]
for row in models:
    evidence=load('evidence/'+row['source'])
    result=evidence['guest_result']['model']
    available=[int(c['result']['stdout'].strip())/1024 for c in evidence['commands'] if c['argv'][-1].startswith('awk ')]
    assert len(available)==1 and available[0]>=1792 and not result['aborted']
    model_admission.append({'source':row['source'],'available_mib':available[0]})
    assert 'libggml-cpu-haswell.so' in result['stderr']
    for bench in result['bench']:
        settings={k:bench[k] for k in bench_keys}
        if bench_reference is None: bench_reference=settings
        else: assert settings==bench_reference
count = sum(len(community[k]) for k in ['cpu','expansion','mechanism','lifecycle'])+len(models)+len(throughput)
assert count == 224 and len(idle) == 6
assert all(r['host_low_memory_samples'] == 0 for r in models+throughput)
result = {'formal_performance_rounds':count,'idle_observations':len(idle),'tree_observations':trees,'identical_model_assets':True,'binary_files':len(assets['arch4g']['manifest']),'model_sha256':assets['arch4g']['model_sha256'],'model_benchmark_fields_identical':bench_keys,'model_backend':'haswell','model_admission':model_admission,'passed':True}
with dest.open('x',encoding='utf-8') as f: json.dump(result,f,indent=2)
assert load('validation/supporting-evidence-final-01.json') == result
print(json.dumps(result))
