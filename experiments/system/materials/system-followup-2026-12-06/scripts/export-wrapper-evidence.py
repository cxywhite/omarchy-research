"""Read only three known user-owned wrapper fixture files, without executing them."""
import base64
import hashlib
import json
from pathlib import Path

root=Path('/var/tmp/omarchy-night-wrapper-20261207-01').resolve();files=[]
for name in ('original-wrapper.sh','sudo','results.json'):
    p=root/name;assert not p.is_symlink() and p.resolve().is_relative_to(root)
    raw=p.read_bytes();assert len(raw)<100000
    files.append(dict(path=name,sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode()))
print(json.dumps(dict(root=str(root),files=files)))
