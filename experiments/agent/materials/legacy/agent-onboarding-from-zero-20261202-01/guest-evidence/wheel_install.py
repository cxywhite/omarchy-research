import io,zipfile,json,hashlib,pathlib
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
