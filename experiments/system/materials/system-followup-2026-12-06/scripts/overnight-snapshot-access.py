PREFIX_B64='ZWNobyAiUmVtb3ZlIFNuYXBwZXIgdGltZWxpbmUgc25hcHNob3RzIGxlYWtlZCBieSBlYXJsaWVyIGRlZmF1bHRzIgoKU05BUFBFUl9DT05GSUdfUEFUSD0iJHtPTUFSQ0hZX1NOQVBQRVJfQ09ORklHX1BBVEg6LS9ldGMvc25hcHBlci9jb25maWdzL3Jvb3R9IgoKYXNfcm9vdCgpIHsKICBpZiAoKCBFVUlEID09IDAgKSk7IHRoZW4KICAgICIkQCIKICBlbHNlCiAgICBzdWRvICIkQCIKICBmaQp9Cgpjb21tYW5kIC12IHNuYXBwZXIgPi9kZXYvbnVsbCB8fCBleGl0IDAKW1sgLWYgJFNOQVBQRVJfQ09ORklHX1BBVEggXV0gfHwgZXhpdCAwCgojIE9ubHkgY2xlYW4gdXAgd2hlbiB0aW1lbGluZSBzbmFwc2hvdHRpbmcgaXMgb2ZmLCBhcyBPbWFyY2h5IGNvbmZpZ3VyZXMgaXQuCiMgQW55b25lIHdobyBkZWxpYmVyYXRlbHkgdHVybmVkIGl0IGJhY2sgb24ga2VlcHMgdGhlaXIgc25hcHNob3RzLiBTbmFwcGVyJ3MKIyBvd24gY3JlYXRlLWNvbmZpZyBsZWF2ZXMgdGhlIGZpbGUgcmVhZGFibGUgYnkgcm9vdCBhbG9uZSwgYW5kIGEgY29uZmlnIHRoaXMKIyB1c2VyIGNhbm5vdCByZWFkIG11c3Qgbm90IHBhc3MgZm9yIG9uZSB0aGF0IHdhbnRzIGl0cyBzbmFwc2hvdHMga2VwdC4KaWYgW1sgLXIgJFNOQVBQRVJfQ09ORklHX1BBVEggXV07IHRoZW4KICBncmVwIC1xRnggJ1RJTUVMSU5FX0NSRUFURT0ibm8iJyAiJFNOQVBQRVJfQ09ORklHX1BBVEgiIHx8IGV4aXQgMAplbHNlCiAgYXNfcm9vdCBncmVwIC1xRnggJ1RJTUVMSU5FX0NSRUFURT0ibm8iJyAiJFNOQVBQRVJfQ09ORklHX1BBVEgiIHx8IGV4aXQgMApmaQoKIyBFYXJsaWVyIGluc3RhbGxzIHJhbiBob3VybHkgdGltZWxpbmUgc25hcHNob3RzLiBMYXRlciBjb25maWdzIHN0b3BwZWQKIyBjcmVhdGluZyB0aGVtIGJ1dCBuZXZlciBkZWxldGVkIHRoZSBleGlzdGluZyBvbmVzLCBhbmQgbnVtYmVyIGNsZWFudXAKIyBza2lwcyBzbmFwc2hvdHMgbWFya2VkIENsZWFudXA9dGltZWxpbmUsIHNvIHRoZXkgcGlsZSB1cCBmb3JldmVyOgojIGh1bmRyZWRzIG9mIHNuYXBzaG90cyBwaW5uaW5nIDEwMCsgR0Igb2YgZXh0ZW50cyBvbiBsb25nLXJ1bm5pbmcgbWFjaGluZXMuCmxlYWtlZD0kKGFzX3Jvb3Qgc25hcHBlciAtYyByb290IC0tY3N2b3V0IGxpc3QgLS1jb2x1bW5zIG51bWJlcixjbGVhbnVwIDI+L2Rldi9udWxsIHwgYXdrIC1GLCAnJDIgPT0gInRpbWVsaW5lIiB7IHByaW50ICQxIH0nIHx8IHRydWUpCltbIC1uICRsZWFrZWQgXV0gfHwgZXhpdCAwCgoKcHJpbnRmICIlc1xuIiAiJGxlYWtlZCIK'
SOURCE_SHA='051ddc00b56054f6764695b47b0aea3869c62e97f9ace42c0817e4dfd9c58b63'

import base64,hashlib,json,os,stat,subprocess,sys
from pathlib import Path
root=Path('/var/tmp/omarchy-night-snapshot-access-20261207-01');assert not root.exists();root.mkdir(mode=0o755)
def write(path,text,mode=0o600):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,mode)
 with os.fdopen(fd,'w') as f:f.write(text)
source=root/'selection-prefix.sh';write(source,base64.b64decode(PREFIX_B64).decode())
stubs=root/'stubs';stubs.mkdir(mode=0o755)
write(stubs/'snapper','#!/usr/bin/python\nimport sys\nassert sys.argv[1:]==["-c","root","--csvout","list","--columns","number,cleanup"]\nprint("number,cleanup\\n1,number\\n22,timeline\\n23,timeline")\n',0o700)
sudo_stub=r"""#!/usr/bin/python
import json,os,subprocess,sys
from pathlib import Path
args=sys.argv[1:];config=Path(os.environ['FIXTURE_CONFIG'])
assert config.parent.parent==Path('/var/tmp/omarchy-night-snapshot-access-20261207-01')
with open(os.environ['FIXTURE_LOG'],'a') as f:f.write(json.dumps(args)+'\n')
if args==['grep','-qFx','TIMELINE_CREATE="no"',str(config)]:
 if os.environ.get('FIXTURE_DENY_READ')=='1':sys.exit(1)
 r=subprocess.run(['/usr/bin/sudo','-n','/usr/bin/grep',*args[1:]],timeout=5);sys.exit(r.returncode)
if args==['snapper','-c','root','--csvout','list','--columns','number,cleanup']:
 r=subprocess.run([os.environ['FIXTURE_SNAPPER'],*args[1:]],timeout=5);sys.exit(r.returncode)
sys.exit(97)
"""
write(stubs/'sudo',sudo_stub,0o700)
creator=r"""
import base64,hashlib,json,os,stat,sys
from pathlib import Path
p=Path(sys.argv[1]);assert p.parent.parent==Path('/var/tmp/omarchy-night-snapshot-access-20261207-01')
assert not p.exists() and not p.is_symlink()
data=base64.b64decode(sys.argv[2]);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'wb') as f:f.write(data)
s=p.stat();print(json.dumps(dict(path=str(p),uid=s.st_uid,mode=stat.S_IMODE(s.st_mode),sha256=hashlib.sha256(p.read_bytes()).hexdigest())))
"""
rows=[]
specs=[('SA01','TIMELINE_CREATE="no"\n',True,False,[22,23]),('SA02','TIMELINE_CREATE="yes"\n',True,False,[]),
       ('SA03','TIMELINE_CREATE="no"\n',True,True,[]),('SA04','TIMELINE_CREATE="no"\n',False,False,[22,23]),
       ('SA05','TIMELINE_CREATE = "no"\n',True,False,[])]
for ident,content,root_only,deny,expected in specs:
 d=root/ident;d.mkdir(mode=0o755);config=d/'root.conf';creation=None
 if root_only:
  r=subprocess.run(['/usr/bin/sudo','-n',sys.executable,'-B','-c',creator,str(config),base64.b64encode(content.encode()).decode()],capture_output=True,text=True,timeout=5)
  assert r.returncode==0,r.stderr;creation=json.loads(r.stdout)
  assert creation['uid']==0 and creation['mode']==0o600 and creation['sha256']==hashlib.sha256(content.encode()).hexdigest()
 else:write(config,content)
 readable=os.access(config,os.R_OK)
 assert readable==(not root_only)
 env=dict(os.environ,PATH=str(stubs)+':/usr/bin:/bin',OMARCHY_SNAPPER_CONFIG_PATH=str(config),FIXTURE_CONFIG=str(config),
          FIXTURE_LOG=str(d/'sudo-log.jsonl'),FIXTURE_SNAPPER=str(stubs/'snapper'),FIXTURE_DENY_READ='1' if deny else '0')
 probe=subprocess.run(['/usr/bin/bash','--noprofile','--norc','-c','command -v sudo; command -v snapper'],capture_output=True,text=True,env=env,timeout=5)
 assert probe.stdout.splitlines()==[str(stubs/'sudo'),str(stubs/'snapper')]
 r=subprocess.run(['/usr/bin/bash',str(source)],capture_output=True,text=True,env=env,timeout=10)
 selected=[int(x) for x in r.stdout.splitlines() if x.isdigit()]
 calls=[json.loads(line) for line in (d/'sudo-log.jsonl').read_text().splitlines()]
 row=dict(id=ident,content=content,root_only=root_only,creation=creation,readable_by_lab=readable,deny_read=deny,
          exit_code=r.returncode,selected=selected,expected=expected,stdout=r.stdout,stderr=r.stderr,sudo_calls=calls)
 write(d/'result.json',json.dumps(row,indent=2));rows.append(row)
 assert r.returncode==0 and selected==expected,row
 assert any(c[0]=='grep' for c in calls)==root_only
result=dict(root=str(root),source_sha256=SOURCE_SHA,prefix_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            adaptation='Original selection prefix; real sudo grep only for five named new fixtures; snapper is synthetic CSV, no deletion backend.',cases=rows)
write(root/'results.json',json.dumps(result,indent=2));print(json.dumps(result))
