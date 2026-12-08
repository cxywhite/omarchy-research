"""Retain exact experiment VM configuration bytes before a state transition."""
import argparse, hashlib, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument('machine', choices=['arch', 'omarchy'])
p.add_argument('label')
a = p.parse_args()
assert a.label.replace('-', '').isalnum()
name = a.machine + '-pressure-4g-2026-12-04'
source = ROOT / 'machines' / name
target = ROOT / 'backups' / a.label
assert source.is_dir() and not target.exists()
items = []
for suffix in ['.vbox', '.vbox-prev']:
    path = source / (name + suffix)
    assert path.is_file()
    data = path.read_bytes()
    items.append((path, data))
target.mkdir()
manifest = []
for path, data in items:
    dest = target / path.name
    with dest.open('xb') as f:
        f.write(data)
    assert dest.read_bytes() == data == path.read_bytes()
    manifest.append({'file': path.name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
with (target / 'manifest.json').open('x', encoding='utf-8') as f:
    json.dump(manifest, f, indent=2)
assert json.loads((target / 'manifest.json').read_text(encoding='utf-8')) == manifest
print(json.dumps({'preserved': manifest, 'directory': str(target)}))
