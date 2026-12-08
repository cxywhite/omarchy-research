import pathlib,sys,json,hashlib,zipfile,io,base64
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
final=json.loads((ROOT/'evidence/final-integrity-completed.json').read_text())
assert not final['remaining_test_processes'] and final['all_integration_cases_passed']
selected={}
for folder in ['originals','adapted-bin','evidence']:
    for f in (ROOT/folder).rglob('*'):
        if f.is_file() and not f.is_symlink():selected[str(f.relative_to(ROOT))]=f
for f in ROOT.glob('*.py'):selected[f.name]=f
for f in (ROOT/'cases').rglob('*'):
    if not f.is_file() or f.is_symlink():continue
    rel=f.relative_to(ROOT)
    if 'caches' in rel.parts or 'cache' in rel.parts or 'sessions' in rel.parts or 'db' in rel.parts:continue
    if f.suffix in ['.json','.jsonl','.log','.yaml','.yml','.md','.history'] or f.name in ['.env','cline','aider','mini','agent']:
        selected[str(rel)]=f
for label,file in {
    'mini-local.py':'packages/mini/site-packages/minisweagent/environments/local.py',
    'mini-interactive.py':'packages/mini/site-packages/minisweagent/agents/interactive.py',
    'mini-config.py':'packages/mini/site-packages/minisweagent/run/utilities/config.py',
    'aider-models.py':'packages/aider/site-packages/aider/models.py',
}.items():selected['upstream-source/'+label]=ROOT/file
manifest=[];buffer=io.BytesIO()
with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
    for name,file in sorted(selected.items()):
        data=file.read_bytes()
        manifest.append({'path':name.replace('\\','/'),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        archive.writestr(name.replace('\\','/'),data)
    archive.writestr('export-manifest.json',json.dumps(manifest,indent=2))
data=buffer.getvalue()
assert len(data)<5*1024*1024
print('EXPORT_FILE_COUNT',len(manifest))
print('EXPORT_SHA256',hashlib.sha256(data).hexdigest())
print('EXPORT_BYTES',len(data))
print('EXPORT_BASE64',base64.b64encode(data).decode())
