import pathlib,json,hashlib
paths=['/usr/share/omarchy/default/omarchy/omarchy-menu.jsonc','/usr/share/omarchy/shell/plugins/menu/MenuModel.js','/usr/share/omarchy/default/agents/skills/omarchy/SKILL.md','/usr/share/omarchy/default/agents/skills/diagnose-crash/SKILL.md','/usr/bin/omarchy-agent-crash','/usr/bin/omarchy-provision-user']
for name in paths:
 p=pathlib.Path(name)
 if p.is_file():
  data=p.read_bytes();print('ASSET_JSON '+json.dumps({'path':name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'text':data.decode()}))
for name in ['.agents/AGENTS.md','.config/opencode/AGENTS.md','.config/opencode/opencode.json','.claude/CLAUDE.md','.codex/AGENTS.md']:
 p=pathlib.Path('/etc/skel')/name
 print('SKELETON_PATH',str(p),'exists',p.exists(),'symlink',p.is_symlink())
 if p.is_file() and p.stat().st_size<12000:print('SKELETON_SOURCE',str(p),'\n'+p.read_text())
