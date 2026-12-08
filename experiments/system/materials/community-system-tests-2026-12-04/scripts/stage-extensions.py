"""Add only absent, reviewed fixture extensions; verify existing bytes."""
import argparse,base64,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy','arch']);p.add_argument('label');a=p.parse_args()
assert a.label.replace('-','').isalnum()
dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists()
port,user=(22407,'wt') if a.machine=='omarchy' else (22408,'lab')
names=['cs-expand.py','cs-memory-check.py']
values={n:base64.b64encode((ROOT/'scripts'/n).read_bytes()).decode() for n in names}
script="""import base64,hashlib,json,pathlib
root=pathlib.Path('/var/lib/community-system-tests-2026-12-04')
assert root.is_dir()
values=json.loads(%r);out={}
for name,value in values.items():
 path=root/name;data=base64.b64decode(value)
 if path.exists():assert path.read_bytes()==data,'Existing extension differs: '+name
 else:
  with path.open('xb') as f:f.write(data)
 assert path.read_bytes()==data
 out[name]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
print(json.dumps(out))
"""%json.dumps(values)
ssh=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1','sudo -n /opt/cross-system-native311/bin/python3.11 -B -']
r=subprocess.run(ssh,input=script.encode(),capture_output=True,timeout=30)
result={'machine':a.machine,'exit_code':r.returncode,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace'),'expected':{n:hashlib.sha256((ROOT/'scripts'/n).read_bytes()).hexdigest() for n in names}}
with dest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==result
print(json.dumps(result));raise SystemExit(r.returncode)
