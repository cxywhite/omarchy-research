import sys,pathlib,tarfile,io,hashlib,json,zipfile,os
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(ROOT))
from lab import write,env_for,run
raw=fetch_artifact('python')
assert hashlib.sha256(raw).hexdigest()=='9c494efad4224aa6f6ed2e0083ff26abd2a743c6698451fd99758974b453a617'
assert not (ROOT/'packages/python').exists()
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
    members=t.getmembers()
    for m in members:
        parts=pathlib.PurePosixPath(m.name).parts
        assert parts and parts[0]=='python' and '..' not in parts
    t.extractall(ROOT/'packages',filter='data')
    for m in members:
        target=ROOT/'packages'/m.name
        if m.isfile():assert hashlib.sha256(target.read_bytes()).digest()==hashlib.sha256(t.extractfile(m).read()).digest()
    print('PYTHON_EXTRACTED',len(members),'members',sum(m.size for m in members),'bytes; files verified')
install='''import io,zipfile,json,hashlib,pathlib
from lab import ROOT,write
def install_wheels(label,raw):
    target=ROOT/'packages'/label
    assert not target.exists()
    with zipfile.ZipFile(io.BytesIO(raw)) as outer:
        manifest=json.loads(outer.read('manifest.json'))
        files={};entries={};total=0
        for rec in manifest:
            data=outer.read(rec['filename'])
            assert hashlib.sha256(data).hexdigest()==rec['sha256']
            with zipfile.ZipFile(io.BytesIO(data)) as wheel:
                for member in wheel.infolist():
                    if member.is_dir():continue
                    path=pathlib.PurePosixPath(member.filename)
                    assert not path.is_absolute() and '..' not in path.parts
                    parts=path.parts
                    if parts[0].endswith('.data'):
                        if parts[1] in ['purelib','platlib']:parts=parts[2:]
                        else:parts=('wheel-data',rec['name'],*parts[1:])
                    dest='/'.join(parts);content=wheel.read(member)
                    digest=hashlib.sha256(content).hexdigest()
                    if dest in files:assert files[dest]==digest,('conflicting wheel file',dest)
                    files[dest]=digest
                    if member.filename.endswith('entry_points.txt'):entries[rec['name']]=content.decode()
        target.mkdir();site=target/'site-packages';site.mkdir()
        for rec in manifest:
            with zipfile.ZipFile(io.BytesIO(outer.read(rec['filename']))) as wheel:
                for member in wheel.infolist():
                    if member.is_dir():continue
                    parts=pathlib.PurePosixPath(member.filename).parts
                    if parts[0].endswith('.data'):
                        if parts[1] in ['purelib','platlib']:parts=parts[2:]
                        else:parts=('wheel-data',rec['name'],*parts[1:])
                    dest=site.joinpath(*parts);data=wheel.read(member)
                    if dest.exists():assert dest.read_bytes()==data;continue
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    write(dest,data,0o755 if member.external_attr>>16 & 0o111 else 0o644)
                    total+=len(data)
            print('WHEEL',rec['name'],rec['version'],rec['sha256'])
        write(target/'manifest.json',json.dumps(manifest,indent=2))
        write(target/'entry-points.json',json.dumps(entries,indent=2))
        print('INSTALLED',label,'packages',len(manifest),'files',len(files),'bytes',total)
        print('CLI_ENTRY',entries.get('aider-chat') or entries.get('mini-swe-agent'))
        return site
'''
compile(install,'wheel_install.py','exec');write(ROOT/'wheel_install.py',install)
from wheel_install import install_wheels
raw=fetch_artifact('aider')
assert hashlib.sha256(raw).hexdigest()=='132579eec1db0213fc0e92ad5826cb826996f6b8a8b17981f327895079357e8f'
site=install_wheels('aider',raw)
p,env=env_for('aider-first-run');env['PYTHONPATH']=str(site)
python=str(ROOT/'packages/python/bin/python3.12')
run('python312-version',[python,'--version'],env,p/'work')
run('aider-version',[python,'-B','-m','aider','--version'],env,p/'work',timeout=60)
run('aider-help',[python,'-B','-m','aider','--help'],env,p/'work',timeout=60)
