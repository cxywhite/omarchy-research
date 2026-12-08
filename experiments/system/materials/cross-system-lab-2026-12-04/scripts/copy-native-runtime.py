"""Copy verified runtime bytes to a new native directory, with exclusive writes."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess

source=pathlib.Path('/opt/cross-system-assets/python311')
target=pathlib.Path('/opt/cross-system-native311')
if target.exists():
    raise FileExistsError('Preserve and inspect the existing runtime directory')
files=sorted([p for part in ['bin','lib'] for p in (source/part).rglob('*') if p.is_file()])
total=sum(p.stat().st_size for p in files)
if shutil.disk_usage('/opt').free<total+150*1024*1024:
    raise RuntimeError('Insufficient native-root space; preserve data')
target.mkdir(mode=0o755)
manifest=[]
for path in files:
    relative=path.relative_to(source)
    output=target/relative
    output.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
    data=path.read_bytes()
    descriptor=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o755 if relative.parts[0]=='bin' else 0o644)
    with os.fdopen(descriptor,'wb') as stream:
        stream.write(data)
    digest=hashlib.sha256(data).hexdigest()
    assert hashlib.sha256(output.read_bytes()).hexdigest()==digest
    manifest.append({'relative':str(relative),'bytes':len(data),'sha256':digest})
fingerprint=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()
with (target/'runtime-manifest.json').open('x') as stream:
    json.dump(manifest,stream,indent=2)
result=subprocess.run([str(target/'bin/python3.11'),'--version'],capture_output=True,text=True,check=True)
print(json.dumps({'file_count':len(files),'total_bytes':total,'manifest_sha256':fingerprint,'version':result.stdout.strip(),'byte_verification':True}))
