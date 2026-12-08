"""Read-only verification after the specifically authorized recovery restart."""
import hashlib, json, pathlib, subprocess, time
ROOT = pathlib.Path('/var/lib/community-system-tests-2026-12-04')
def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()
def run(args):
    r = subprocess.run(args, capture_output=True, text=True, timeout=20)
    return {'exit_code': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}
files = {n: digest(ROOT/n) for n in ['cs-worker', 'log-input.bin', 'cs-fixture-4g-v2.py', 'cs-expand-4g-v3.py']}
preserved = []
for p in sorted((ROOT/'data').glob('*-persistent.bin')):
    mib = p.stat().st_size//1048576
    expected = ROOT/'data'/f'expansion-{mib}m.bin'
    row = {'file': p.name, 'bytes': p.stat().st_size, 'sha256': digest(p), 'expected': digest(expected)}
    assert row['sha256'] == row['expected']; preserved.append(row)
model = pathlib.Path('/opt/cross-system-assets/community-cpu-model-2026-12-04/qwen2.5-0.5b-instruct-q4-k-m.gguf')
sha = digest(model); assert sha == '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'
events = run(['journalctl','-k','-b','--no-pager','-o','short-monotonic'])
terms = ['BTRFS error','I/O error','corrupt','Out of memory','oom-kill','clocksource','tsc:','watchdog']
selected = [l for l in events['stdout'].splitlines() if any(t.lower() in l.lower() for t in terms)]
waits = []
for _ in range(20):
    start = time.monotonic(); time.sleep(.05); waits.append((time.monotonic()-start)*1000)
print(json.dumps({'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'fixtures_sha256':files,'persistent_outputs':preserved,'model_sha256':sha,'kernel_messages':selected,'meminfo':pathlib.Path('/proc/meminfo').read_text(),'sleep50_ms':waits,'filesystems':run(['findmnt','-o','TARGET,FSTYPE,OPTIONS','/','/opt/cross-system-assets']),'running_experiments':run(['systemctl','list-units','cs-*','crossbench-*','crossagent-*','--type=service','--state=running','--no-legend','--plain'])}))
