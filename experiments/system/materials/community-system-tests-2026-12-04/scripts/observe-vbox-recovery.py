"""Read-only VM introspection; preserve recovery diagnostics without guest access."""
import argparse, datetime, json, pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]
VBOX = r'D:\App\VirtualBox\VBoxManage.exe'
NAME = 'omarchy-pressure-4g-2026-12-04'
p = argparse.ArgumentParser(); p.add_argument('label'); a = p.parse_args()
assert a.label.replace('-', '').isalnum()
dest = ROOT / 'evidence' / (a.label + '.jsonl'); assert not dest.exists()
commands = [
    ['list', 'runningvms'],
    ['showvminfo', NAME, '--machinereadable'],
    ['debugvm', NAME, 'osdetect'],
    ['debugvm', NAME, 'osinfo'],
    ['debugvm', NAME, 'osdmesg', '--lines=100'],
    ['debugvm', NAME, 'stack', '--cpu=0'],
    ['debugvm', NAME, 'stack', '--cpu=3'],
    ['debugvm', NAME, 'info', 'cpumguest'],
]
with dest.open('x', encoding='utf-8') as f:
    for args in commands:
        try:
            r = subprocess.run([VBOX] + args, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=35)
            row = {'time': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'args': args, 'exit_code': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}
        except subprocess.TimeoutExpired as e:
            row = {'args': args, 'timeout': str(e)}
        f.write(json.dumps(row) + '\n'); f.flush()
        print(json.dumps({'args': args, 'exit_code': row.get('exit_code'), 'stdout': row.get('stdout', '')[:1800], 'stderr': row.get('stderr', '')[:500]}), flush=True)
log = ROOT / 'machines' / NAME / 'Logs' / 'VBox.log'
target = ROOT / 'evidence' / (a.label + '-vbox.log')
data = log.read_bytes()
with target.open('xb') as f: f.write(data)
assert target.read_bytes() == data
assert len([json.loads(l) for l in dest.read_text(encoding='utf-8').splitlines()]) == len(commands)
