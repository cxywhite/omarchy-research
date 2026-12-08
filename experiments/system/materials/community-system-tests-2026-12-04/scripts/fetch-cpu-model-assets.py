"""Fetch pinned public artifacts, verify published hashes, never execute them."""
import datetime,hashlib,json,pathlib,subprocess,tarfile,urllib.parse,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
ASSETS=OLD/'guest-assets/community-cpu-model-2026-12-04'
items=[
 ('llama-b11046-bin-ubuntu-x64.tar.gz','https://github.com/ggml-org/llama.cpp/releases/download/b11046/llama-b11046-bin-ubuntu-x64.tar.gz','ca14dec04b4c5725b6373681cc3685c5dbb914301f7f8be6c89649c0a68734a9',100*2**20),
 ('qwen2.5-0.5b-instruct-q4-k-m.gguf','https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf','74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db',491400032),
]
assert not subprocess.check_output([r'D:\App\VirtualBox\VBoxManage.exe','list','runningvms'],text=True).strip(),'Download outside benchmark windows'
assert not ASSETS.exists();ASSETS.mkdir()
ledger=ROOT/'evidence/cpu-model-download-01.jsonl';assert not ledger.exists()
with ledger.open('x',encoding='utf-8') as journal:
 for name,url,expected,limit in items:
  p=ASSETS/name;h=hashlib.sha256();total=0;started=datetime.datetime.now(datetime.timezone.utc).isoformat()
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'Omarchy-lab-research'})
   with urllib.request.urlopen(req,timeout=30) as response,p.open('xb') as f:
    final=urllib.parse.urlparse(response.geturl());assert final.scheme=='https'
    host=final.hostname;assert host and (host.endswith('.githubusercontent.com') or host.endswith('.huggingface.co') or host.endswith('.hf.co') or host in ['github.com','huggingface.co'])
    declared=response.headers.get('Content-Length')
    if declared:assert int(declared)<=limit
    while True:
     block=response.read(1024*1024)
     if not block:break
     total+=len(block);assert total<=limit;f.write(block);h.update(block)
   assert h.hexdigest()==expected,'Published hash mismatch'
   check=hashlib.sha256()
   with p.open('rb') as f:
    for block in iter(lambda:f.read(1024*1024),b''):check.update(block)
   assert check.hexdigest()==expected
   row={'name':name,'source':url,'started_utc':started,'bytes':total,'sha256':expected,'status':'verified'}
   journal.write(json.dumps(row)+'\n');journal.flush();print(json.dumps(row),flush=True)
  except Exception as e:
   journal.write(json.dumps({'name':name,'status':'failed','bytes_retained':total,'error_type':type(e).__name__,'error':str(e)})+'\n');journal.flush();raise
 archive=ASSETS/items[0][0]
 with tarfile.open(archive,'r:gz') as tar:
  members=[{'name':m.name,'size':m.size,'type':m.type.decode('ascii','replace'),'link':m.linkname} for m in tar.getmembers()]
 p=ROOT/'sources/llama-b11046-archive-manifest.json'
 with p.open('x',encoding='utf-8') as f:json.dump(members,f,indent=2)
 assert json.loads(p.read_text(encoding='utf-8'))==members
 print(json.dumps({'archive_members':len(members),'total_unpacked_bytes':sum(m['size'] for m in members)}),flush=True)
