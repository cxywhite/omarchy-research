"""Use canonical Git blob bytes after diagnosing Windows checkout CRLF."""
from pathlib import Path
import ast, base64, hashlib, json, subprocess

ROOT=Path(__file__).resolve().parents[1]
repo=ROOT.parents[2]/'research-basecamp-omarchy-20261130'
commit='58a8c6aec092c4dd92fce019d941d0dc63794209'
raw=subprocess.check_output(['git','-C',str(repo),'show',commit+':bin/omarchy-migrate'])
checkout=(ROOT/'sources/omarchy/bin/omarchy-migrate').read_bytes()
assert b'\r\n' in checkout and b'\r' not in raw
assert checkout.replace(b'\r\n',b'\n')==raw
target=ROOT/'sources/omarchy-git-objects/bin/omarchy-migrate'
target.parent.mkdir(parents=True,exist_ok=True)
with target.open('xb') as f:f.write(raw)
assert target.read_bytes()==raw
previous=(ROOT/'scripts/guest-migration-recovery-v1.py').read_text(encoding='utf-8')
header,body=previous.split('\n',1)
assert header.startswith('SOURCE_B64=')
assert body.count("FIX=BASE/'migration-recovery-fixtures-v1'")==1
body=body.replace("FIX=BASE/'migration-recovery-fixtures-v1'","FIX=BASE/'migration-recovery-fixtures-v2'",1)
assert body.count('initial=invoke(live,state)')==1
body=body.replace('initial=invoke(live,state)','initial=invoke(live,state)\nassert initial[\'rc\']==0, initial',1)
body=body.replace("print('MIGRATION_SUITE_COMPLETE',flush=True)","assert all(x['passed'] for x in checks), checks\nprint('MIGRATION_SUITE_COMPLETE',flush=True)",1)
code='SOURCE_B64='+repr(base64.b64encode(raw).decode())+'\n'+body
compile(code,'guest-migration-recovery-v2.py','exec')
out=ROOT/'scripts/guest-migration-recovery-v2.py'
with out.open('x',encoding='utf-8',newline='\n') as f:f.write(code)
assert out.read_text(encoding='utf-8')==code
record={'commit':commit,'source':'omarchy-git-objects/bin/omarchy-migrate',
        'git_blob_sha256':hashlib.sha256(raw).hexdigest(),'checkout_sha256':hashlib.sha256(checkout).hexdigest(),
        'only_difference':'CRLF working-tree checkout versus LF canonical Git object',
        'first_round':'Bash rejected CRLF before migrations ran; all first-round fixtures retained',
        'public_url':'https://github.com/omacom/omarchy/blob/'+commit+'/bin/omarchy-migrate'}
p=ROOT/'validation/migration-source-selection-v2.json'
with p.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads(p.read_text())==record
print(json.dumps(record))
