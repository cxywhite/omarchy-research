"""Add versioned fixtures to new 4-GiB copies; never overwrite existing files."""
import argparse,base64,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('label');a=p.parse_args()
assert a.label.replace('-','').isalnum();dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists()
port,user,alias=(22417,'wt',22407) if a.machine=='omarchy4g' else (22418,'lab',22408)
names=['cs-fixture-4g-v2.py','cs-expand-4g-v3.py','cs-process-tree.py'];files={n:base64.b64encode((ROOT/'scripts'/n).read_bytes()).decode() for n in names}
script="""import base64,hashlib,json,pathlib,subprocess
root=pathlib.Path('/var/lib/community-system-tests-2026-12-04');assert root.is_dir()
files=json.loads(%r);out={}
for name,value in files.items():
 p=root/name;data=base64.b64decode(value)
 if p.exists():assert p.read_bytes()==data,'Keep differing fixture'
 else:
  with p.open('xb') as f:f.write(data)
 assert p.read_bytes()==data
 out[name]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
out['runtime_sha256']=hashlib.sha256(pathlib.Path('/opt/cross-system-native311/bin/python3.11').read_bytes()).hexdigest()
out['worker_sha256']=hashlib.sha256((root/'cs-worker').read_bytes()).hexdigest()
out['kernel']=subprocess.check_output(['uname','-r'],text=True).strip()
print(json.dumps(out))
"""%json.dumps(files)
ssh=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=[127.0.0.1]:'+str(alias),'-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1','sudo -n /opt/cross-system-native311/bin/python3.11 -B -']
r=subprocess.run(ssh,input=script.encode(),capture_output=True,timeout=30)
result={'machine':a.machine,'exit_code':r.returncode,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace')}
with dest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==result
print(json.dumps(result));raise SystemExit(r.returncode)
