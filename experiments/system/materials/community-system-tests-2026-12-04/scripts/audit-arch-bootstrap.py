import pathlib,hashlib,json,os
r=pathlib.Path('/var/lib/community-system-tests-2026-12-04')
expected=json.loads('{"cs-fixture.py": "1d837e4319cfd70e6b856216700ba039b5523e35ef104de5460ef7aaea2cbfdf", "cs-worker.c": "f2ceb5c5651568c67e0781f8732822a9307ed2b9ff513c57be94d75f3699340c", "cs-worker": "bca907e055c956b10f6d6dae30edfcf637f8391e5475f3ca9457e9a658d3d5ea", "cs-expand.py": "9db51ad87e3ebf11495494e7cac00c1dcf58b64afa87a22aa0b9fcf03dd14b48", "log-input.bin": "da4c97d1f3fc04324b0610e10ca40a6b534c45dcdd87cb7b4ac4649bec38d986"}')
results=[]
for name,wanted in expected.items():
 p=r/name;h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(65536),b''):h.update(block)
 actual=h.hexdigest();results.append({'file':name,'bytes':p.stat().st_size,'sha256':actual,'matches':actual==wanted})
assert all(x['matches'] for x in results)
assert os.access(r/'cs-worker',os.X_OK)
print(json.dumps({'copied_assets_verified':results,'gcc_required_for_execution':False,'passed':True}))
