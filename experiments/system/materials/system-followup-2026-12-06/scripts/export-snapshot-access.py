"""Read exact files from the dedicated root-only access test, preserving originals."""
import base64
import hashlib
import json
from pathlib import Path

root=Path('/var/tmp/omarchy-night-snapshot-access-20261207-01').resolve()
names=['selection-prefix.sh','stubs/sudo','stubs/snapper','results.json']
for ident in ('SA01','SA02','SA03','SA04','SA05'):
    names.extend([f'{ident}/root.conf',f'{ident}/result.json',f'{ident}/sudo-log.jsonl'])
files=[]
for name in names:
    p=root/name;assert not p.is_symlink() and p.resolve().is_relative_to(root)
    data=p.read_bytes();assert len(data)<100000
    files.append(dict(path=name,sha256=hashlib.sha256(data).hexdigest(),base64=base64.b64encode(data).decode()))
print(json.dumps(dict(root=str(root),files=files)))
