"""Read only the six named files created by the isolated update-lock experiment."""
import base64
import hashlib
import json
from pathlib import Path

root=Path('/var/tmp/omarchy-night-lock-20261207-01').resolve()
names=['original-lock.sh','bash-env.sh','holder-diagnostic-before-contender.txt',
       'released-diagnostic-before-reacquire.txt','runtime/omarchy-update.lock','results.json']
records=[]
for name in names:
    p=root/name
    assert not p.is_symlink() and p.resolve().is_relative_to(root)
    data=p.read_bytes();assert len(data)<100000
    records.append(dict(path=name,sha256=hashlib.sha256(data).hexdigest(),base64=base64.b64encode(data).decode()))
print(json.dumps(dict(root=str(root),files=records)))
