from pathlib import Path
import json,subprocess,shutil,os
print('CLIENT_PATHS',json.dumps({x:shutil.which(x) for x in ['codex','dsh','cline','aider','python3','node','omarchy-agent','herdr']}))
for p in ['/tmp/omarchy-agent-onboarding-20261202-01','/var/tmp/omarchy-agent-supplement-20261202-02','/home/test-user/agent-tests','/home/test-user/.local/share/mise/installs','/home/test-user/.codex/config.toml','/home/test-user/.codex/auth.json','/etc/systemd/system/os-agent-verdict.service']:
 q=Path(p);print('EXISTS',p,q.exists())
 if q.is_dir(): print('ENTRIES',p, sorted(x.name for x in q.iterdir())[:30])
p=subprocess.run(['pacman','-Q','omarchy'],capture_output=True,text=True);print('OS',p.stdout.strip())
print('ENV_PRESENT',json.dumps({x:bool(os.environ.get(x)) for x in ['DEEPSEEK_API_KEY','OPENAI_API_KEY']}))
