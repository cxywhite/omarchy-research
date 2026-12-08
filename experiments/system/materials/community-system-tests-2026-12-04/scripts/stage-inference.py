"""Add the inference fixture, refusing any differing pre-existing contents."""
import argparse,base64,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('label');p.add_argument('--fixture',choices=['cs-inference.py','cs-inference-4g-v2.py','cs-throughput.py'],default='cs-inference.py');a=p.parse_args()
assert a.label.replace('-','').isalnum();dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists();data=(ROOT/'scripts'/a.fixture).read_bytes()
port,user,alias=(22417,'wt',22407) if a.machine=='omarchy4g' else (22418,'lab',22408)
script="""import pathlib,base64,hashlib,json
p=pathlib.Path('/var/lib/community-system-tests-2026-12-04')/%r;data=base64.b64decode(%r)
assert p.parent.is_dir()
if p.exists():assert p.read_bytes()==data
else:
 with p.open('xb') as f:f.write(data)
assert p.read_bytes()==data
print(json.dumps({'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}))
"""%(a.fixture,base64.b64encode(data).decode())
cmd=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=[127.0.0.1]:'+str(alias),'-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1','sudo -n /opt/cross-system-native311/bin/python3.11 -B -']
r=subprocess.run(cmd,input=script.encode(),capture_output=True,timeout=30)
v={'machine':a.machine,'sha256':hashlib.sha256(data).hexdigest(),'exit_code':r.returncode,'stdout':r.stdout.decode(),'stderr':r.stderr.decode()}
with dest.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
assert json.loads(dest.read_text())==v;print(json.dumps(v));raise SystemExit(r.returncode)
