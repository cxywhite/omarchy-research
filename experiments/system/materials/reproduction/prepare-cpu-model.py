"""Download two pinned CPU-benchmark assets into a new directory; never install."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, tarfile, urllib.request
ASSETS=[
 {'name':'llama-b11046-bin-ubuntu-x64.tar.gz','url':'https://github.com/ggml-org/llama.cpp/releases/download/b11046/llama-b11046-bin-ubuntu-x64.tar.gz','sha256':'ca14dec04b4c5725b6373681cc3685c5dbb914301f7f8be6c89649c0a68734a9','max_bytes':100*2**20},
 {'name':'qwen2.5-0.5b-instruct-q4-k-m.gguf','url':'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf','sha256':'74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db','max_bytes':491400032}
]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for data in iter(lambda:f.read(2**20),b''):h.update(data)
 return h.hexdigest()
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
 a=parser.parse_args();out=a.output.expanduser().resolve()
 out.mkdir(parents=False,exist_ok=False)
 records=[]
 for item in ASSETS:
  p=out/item['name'];total=0
  req=urllib.request.Request(item['url'],headers={'User-Agent':'omarchy-research-reproduction'})
  with urllib.request.urlopen(req,timeout=60) as response,p.open('xb') as f:
   for data in iter(lambda:response.read(2**20),b''):
    total+=len(data)
    if total>item['max_bytes']:raise ValueError('asset exceeds recorded bound; partial file retained')
    f.write(data)
  if sha(p)!=item['sha256']:raise ValueError('asset hash mismatch; file retained for inspection')
  records.append({**item,'bytes':total})
 target=out/'llama-b11046';target.mkdir(exist_ok=False)
 with tarfile.open(out/ASSETS[0]['name'],'r:gz') as archive:
  members=archive.getmembers()
  if sum(m.size for m in members)>64*2**20:raise ValueError('unexpected archive size')
  for m in members:
   q=PurePosixPath(m.name)
   if q.is_absolute() or '..' in q.parts or not q.parts or q.parts[0]!='llama-b11046':raise ValueError('unexpected archive path')
   if m.isdir():continue
   if len(q.parts)!=2 or not (m.isfile() or m.issym()):raise ValueError('unexpected archive member')
   if m.isfile():
    p=target/q.name
    with archive.extractfile(m) as source,p.open('xb') as dest:
     for block in iter(lambda:source.read(2**20),b''):dest.write(block)
    p.chmod(0o755 if m.mode&0o111 else 0o644)
  for m in members:
   if m.issym():
    link=PurePosixPath(m.linkname)
    if len(link.parts)!=1 or link.name in ('.','..'):raise ValueError('unexpected symlink target')
    (target/PurePosixPath(m.name).name).symlink_to(link.name)
 with (out/'asset-manifest.json').open('x',encoding='utf-8') as f:json.dump(records,f,indent=2)
 print(json.dumps({'assets':len(records),'status':'verified','runtime':'llama-b11046'}))
if __name__=='__main__':main()
