import pathlib,json,hashlib,subprocess
R=pathlib.Path('/tmp/omarchy-agent-integration-supplement-20261202-01')
before=json.loads((R/'evidence/before-hashes.json').read_text())
checks={}
for name,digest in before.items():
 p=pathlib.Path(name);current=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
 checks[name]={'before':digest,'after':current,'unchanged':current==digest}
q=subprocess.run(['/usr/bin/pacman','-Q','omarchy'],capture_output=True,text=True,timeout=10)
print('FINAL_READONLY_CHECK '+json.dumps({'version':q.stdout.strip(),'checks':checks,'all_system_targets_unchanged':all(x['unchanged'] for x in checks.values()),'missing_previous_root':not pathlib.Path('/tmp/omarchy-agent-onboarding-from-zero-20261202-01').exists()}))
for p in sorted(R.rglob('*')):
 if p.is_file() and not p.is_symlink():
  data=p.read_bytes();assert len(data)<200000
  print('OWNED_FILE_JSON '+json.dumps({'path':str(p.relative_to(R)),'sha256':hashlib.sha256(data).hexdigest(),'text':data.decode()}))
