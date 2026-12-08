from pathlib import Path
import urllib.request,json,hashlib
R=Path(__file__).resolve().parent
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Omarchy-isolated-agent-study','Accept':'application/vnd.github+json'}),timeout=120) as r:return r.read()
url='https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest'
raw=fetch(url)
with (R/'references/python-build-release.json').open('xb') as f:f.write(raw)
assert (R/'references/python-build-release.json').read_bytes()==raw
obj=json.loads(raw)
items=[a for a in obj['assets'] if a['name'].startswith('cpython-3.12.') and 'x86_64-unknown-linux-gnu-install_only.tar.gz' in a['name'] and a['name'].endswith('.tar.gz')]
assert len(items)==1,[(a['name'],a.get('digest')) for a in items]
asset=items[0]
print('PYTHON_ASSET',json.dumps({k:asset.get(k) for k in ['name','size','digest','browser_download_url']}),flush=True)
digest=asset.get('digest')
if not digest:
    checksum=next(a for a in obj['assets'] if a['name']==asset['name']+'.sha256')
    digest='sha256:'+fetch(checksum['browser_download_url']).decode().split()[0]
assert digest.startswith('sha256:')
data=fetch(asset['browser_download_url'])
assert hashlib.sha256(data).hexdigest()==digest.split(':')[1]
p=R/'artifacts/python-linux.tar.gz'
with p.open('xb') as f:f.write(data)
assert hashlib.sha256(p.read_bytes()).hexdigest()==digest.split(':')[1]
print('PYTHON_VERIFIED',digest,len(data),flush=True)
