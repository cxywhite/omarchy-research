import pathlib,sys,json,os,shlex,uuid
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
name=sys.argv[1]
assert name in ['cline-integrated','aider-integrated','mini-integrated']
p=ROOT/'cases'/name
cfg=json.loads((p/'runtime.json').read_text())
env=cfg['env'];args=cfg['program']+sys.argv[2:]
record={'argv':args,'cwd':os.getcwd(),'home':env['HOME']}
with (p/'argv.jsonl').open('a') as f:f.write(json.dumps(record)+'\n')
print('$ '+shlex.join(args),flush=True)
log=p/('terminal-'+uuid.uuid4().hex+'.log')
assert not log.exists()
os.execve('/usr/bin/script',['script','-q','-f','-e','--log-out',str(log),'-c',shlex.join(args)],env)
