"""Install pinned test binaries into a new guest fixture directory only."""
import argparse,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);p.add_argument('label');a=p.parse_args()
assert a.label.replace('-','').isalnum();dest=ROOT/'evidence'/(a.label+'.json');assert not dest.exists()
port,user,alias=(22417,'wt',22407) if a.machine=='omarchy4g' else (22418,'lab',22408)
script=r'''
import hashlib,json,os,pathlib,subprocess,tarfile
ROOT=pathlib.Path('/var/lib/community-system-tests-2026-12-04')
assets=pathlib.Path('/opt/cross-system-assets/community-cpu-model-2026-12-04')
archive=assets/'llama-b11046-bin-ubuntu-x64.tar.gz';model=assets/'qwen2.5-0.5b-instruct-q4-k-m.gguf'
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
assert sha(archive)=='ca14dec04b4c5725b6373681cc3685c5dbb914301f7f8be6c89649c0a68734a9'
assert model.is_file() and model.stat().st_size==491400032
target=ROOT/'llama-b11046';assert not target.exists();target.mkdir()
with tarfile.open(archive,'r:gz') as tar:
 members=tar.getmembers();assert sum(m.size for m in members)<64*2**20
 for m in members:
  path=pathlib.PurePosixPath(m.name);assert path.parts[0]=='llama-b11046' and '..' not in path.parts
  if m.isdir():continue
  assert len(path.parts)==2 and (m.isfile() or m.issym()),m.name
  output=target/path.name;assert not output.exists() and not output.is_symlink()
  if m.isfile():
   source=tar.extractfile(m)
   with output.open('xb') as f:
    for block in iter(lambda:source.read(65536),b''):f.write(block)
   assert output.stat().st_size==m.size;os.chmod(output,0o755 if m.mode&0o111 else 0o644)
 for m in members:
  if m.issym():
   link=pathlib.PurePosixPath(m.linkname);assert len(link.parts)==1 and link.name not in ['.','..']
   (target/pathlib.PurePosixPath(m.name).name).symlink_to(link.name)
manifest={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in target.iterdir() if p.is_file() and not p.is_symlink()}
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(target)
results={}
for name,args in [('version',['--version']),('help',['--help'])]:
 r=subprocess.run([str(target/'llama-bench')]+args,env=env,capture_output=True,text=True,timeout=20)
 results[name]={'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
print(json.dumps({'manifest':manifest,'model_sha256':sha(model),'inspection':results}))
'''
cmd=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=[127.0.0.1]:'+str(alias),'-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1','sudo -n /opt/cross-system-native311/bin/python3.11 -B -']
r=subprocess.run(cmd,input=script.encode(),capture_output=True,timeout=120)
record={'machine':a.machine,'exit_code':r.returncode,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace')}
with dest.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==record
if r.returncode:print(json.dumps(record))
else:
 b=json.loads(record['stdout']);print(json.dumps({'machine':a.machine,'files':len(b['manifest']),'model_sha256':b['model_sha256'],'inspection':b['inspection']}))
raise SystemExit(r.returncode)
