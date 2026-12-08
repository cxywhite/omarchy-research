"""Execute a reviewed local Python observer and preserve exact input and output."""
import argparse,hashlib,json,pathlib,subprocess,time
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('label');p.add_argument('script');a=p.parse_args()
assert a.label.replace('-','').isalnum() and pathlib.Path(a.script).name==a.script
dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists();data=(ROOT/'scripts'/a.script).read_bytes()
port,user,alias=(22417,'wt',22407) if a.machine=='omarchy4g' else (22418,'lab',22408)
cmd=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=[127.0.0.1]:'+str(alias),'-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1','sudo -n /opt/cross-system-native311/bin/python3.11 -B -']
t=time.monotonic();r=subprocess.run(cmd,input=data,capture_output=True,timeout=180)
result={'machine':a.machine,'script':a.script,'script_sha256':hashlib.sha256(data).hexdigest(),'input':data.decode(),'host_seconds':time.monotonic()-t,'exit_code':r.returncode,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace')}
with dest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==result
summary={k:v for k,v in result.items() if k not in ['input','stdout']};summary['stdout_preview']=result['stdout'][:3000];summary['stdout_characters']=len(result['stdout'])
print(json.dumps(summary));raise SystemExit(r.returncode)
