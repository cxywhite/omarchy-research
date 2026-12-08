import pathlib,subprocess,json,hashlib,base64
root=pathlib.Path('/home/test-user/agent-tests/dsh-os-attribution-20261201-01')
om=pathlib.Path('/usr/share/omarchy')
pkg=pathlib.Path('/home/test-user/.local/share/mise/installs/npm-deepseek-ai-dsh/0.2.2-rc.5/node_modules/@deepseek-ai/dsh')
r={'sources':{},'dsh_docs':{},'baseline_hashes':{},'binding_matches':[]}
for name in ['hyprland.md','plugins.md']:
 p=om/'default/agents/skills/omarchy'/name
 if p.is_file():r['sources'][str(p)]=p.read_text()
for p in [pathlib.Path('/home/test-user/.config/omarchy/defaults/agent'),pathlib.Path('/home/test-user/.config/systemd/user/dsh-web.service'),pathlib.Path('/home/test-user/.config/systemd/user/dsh-relay.service'),om/'bin/omarchy-agent',om/'bin/omarchy-crash-watch',om/'bin/omarchy-agent-crash']:
 if p.is_file():r['baseline_hashes'][str(p)]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'mtime_ns':p.stat().st_mtime_ns}
doc=pkg/'docs'
r['dsh_doc_files']=[str(p.relative_to(pkg)) for p in doc.rglob('*.md')] if doc.is_dir() else []
args=['rg','-n','--max-count','4',r'workspace-write|read-only|bwrap|\.agents/skills|\.dsh|persist|session.*(path|directory)|sandbox-policy',str(doc),str(pkg/'src'),str(pkg/'README.md')]
p=subprocess.run(args,capture_output=True,text=True,timeout=15)
r['dsh_source_matches']=p.stdout[:30000]
data=json.loads((pkg/'package.json').read_text())
r['dsh_dependencies']=data.get('dependencies',{})
p=subprocess.run(['rg','-n','--max-count','8','omarchy-agent',str(om/'default/hypr')],capture_output=True,text=True,timeout=10)
r['binding_matches']=p.stdout.splitlines()[:25]
p=subprocess.run(['/home/test-user/.local/share/mise/installs/npm-deepseek-ai-dsh/0.2.2-rc.5/node_modules/.bin/dsh','--help'],capture_output=True,text=True,timeout=15)
r['dsh_help']=p.stdout[:20000]
data=json.dumps(r,ensure_ascii=False,indent=2).encode();p=root/'evidence/session-summary.json'
with p.open('xb') as f:f.write(data)
assert p.read_bytes()==data
print('RUNTIME_AUDIT_FINISHED',flush=True)
print('ARTIFACT '+json.dumps({'name':'session-summary.json','base64':base64.b64encode(data).decode(),'sha256':hashlib.sha256(data).hexdigest()}),flush=True)
