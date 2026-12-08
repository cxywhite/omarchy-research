import pathlib,sys,json,subprocess,difflib,time,hashlib
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(ROOT))
from lab import write,env_for,run
source=(ROOT/'mock_provider.py').read_text()
needle='''            def do_GET(self):
                outer.events.append({"action":"get","path":self.path[:120]})'''
replacement='''            def do_GET(self):
                if self.path=="/__events": self.reply(200,outer.events);return
                if self.path=="/__stop":
                    self.reply(200,{"stopping":True})
                    threading.Thread(target=outer.server.shutdown,daemon=True).start();return
                outer.events.append({"action":"get","path":self.path[:120]})'''
assert needle in source;source=source.replace(needle,replacement)
needle='''                if "/responses" in self.path:'''
replacement='''                if any(t.get("function",{}).get("name")=="bash" for t in body.get("tools",[])):
                    seen_tool=any(m.get("role")=="tool" for m in body.get("messages",[]))
                    command="echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT" if seen_tool else "printf 'OMARCHY_PROTOCOL_OK\\\\n'"
                    tool={"id":"call_fixture_"+str(i),"type":"function","function":{"name":"bash","arguments":json.dumps({"command":command})}}
                    outer.events.append({"fixture_command":command,"request":i})
                    self.reply(200,{"id":"chatcmpl_fixture_"+str(i),"object":"chat.completion","created":1,"model":body.get("model"),"choices":[{"index":0,"message":{"role":"assistant","content":"Execute the isolated fixture action.","tool_calls":[tool]},"finish_reason":"tool_calls"}],"usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15}})
                    return
                if "/responses" in self.path:'''
assert needle in source;source=source.replace(needle,replacement)
source+='''
if __name__=="__main__":
    import os,pathlib
    ROOT=pathlib.Path(__file__).resolve().parent
    from lab import write
    eventfile=ROOT/'evidence/provider-events.jsonl'
    write(eventfile,'')
    class Events(list):
        def append(self,value):
            super().append(value)
            with eventfile.open('a') as f:f.write(json.dumps(value)+'\\n')
    provider=MockProvider()
    provider.events=Events()
    write(ROOT/'evidence/provider-ready.json',json.dumps({'url':provider.url,'pid':os.getpid()}))
    try:provider.server.serve_forever()
    finally:provider.server.server_close()
'''
compile(source,'provider_service.py','exec');write(ROOT/'provider_service.py',source)
p,e=env_for('model-service')
log=(ROOT/'evidence/provider-process.log').open('x')
proc=subprocess.Popen(['/usr/bin/python3','-B',str(ROOT/'provider_service.py')],cwd=ROOT,env=e,stdout=log,stderr=log,start_new_session=True)
for _ in range(50):
    if (ROOT/'evidence/provider-ready.json').exists():break
    time.sleep(.1)
assert proc.poll() is None
print('LOCAL_MODEL_FIXTURE', (ROOT/'evidence/provider-ready.json').read_text())
adapted=ROOT/'adapted-bin';adapted.mkdir()
branches='''cline)
  command=(cline --plan)
  if [[ -n ${prompt:-} ]]; then command+=(-- "$prompt"); else command+=(--tui); fi
  ;;
aider)
  command=(aider)
  [[ -n ${prompt:-} ]] && command+=("--message=$prompt")
  ;;
mini)
  command=(mini)
  [[ -n ${prompt:-} ]] && command+=("--task=$prompt" --exit-immediately)
  ;;
'''
for name in ['omarchy-agent','omarchy-default-agent']:
    original=(ROOT/'originals'/name).read_text();changed=original
    if name=='omarchy-agent':
        needle='case "$agent" in\nopencode)';assert changed.count(needle)==1
        changed=changed.replace(needle,'case "$agent" in\n'+branches+'opencode)')
    else:
        needle='*)\n  echo "Usage: omarchy-default-agent';assert changed.count(needle)==1
        changed=changed.replace(needle,'cline) agent="cline"; name="Cline" ;;\naider) agent="aider"; name="Aider" ;;\nmini | mini-swe-agent) agent="mini"; name="mini-SWE-agent" ;;\n'+needle)
        changed=changed.replace('|amp|commandcode]','|amp|commandcode|cline|aider|mini]')
        changed=changed.replace('|amp|commandcode>','|amp|commandcode|cline|aider|mini>')
    write(adapted/name,changed,0o755)
    patch=''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),fromfile='original/'+name,tofile='adapted/'+name))
    write(ROOT/'evidence'/(name+'.patch'),patch)
    print(patch)
    print('DIFF_COUNTS',name,{'added':sum(l.startswith('+') and not l.startswith('+++') for l in patch.splitlines()),'removed':sum(l.startswith('-') and not l.startswith('---') for l in patch.splitlines())})
    run(name+'-syntax',['bash','-n',str(adapted/name)],e,p/'work')
runner='''import pathlib,sys,json,os,shlex,uuid
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
name=sys.argv[1]
assert name in ['cline-integrated','aider-integrated','mini-integrated']
p=ROOT/'cases'/name
cfg=json.loads((p/'runtime.json').read_text())
env=cfg['env'];args=cfg['program']+sys.argv[2:]
record={'argv':args,'cwd':os.getcwd(),'home':env['HOME']}
with (p/'argv.jsonl').open('a') as f:f.write(json.dumps(record)+'\\n')
print('$ '+shlex.join(args),flush=True)
log=p/('terminal-'+uuid.uuid4().hex+'.log')
assert not log.exists()
os.execve('/usr/bin/script',['script','-q','-f','-e','--log-out',str(log),'-c',shlex.join(args)],env)
'''
compile(runner,'run_agent.py','exec');write(ROOT/'run_agent.py',runner)
print('SYSTEM_SOURCES_UNCHANGED',{name:hashlib.sha256((pathlib.Path('/usr/bin')/name).read_bytes()).hexdigest()==hashlib.sha256((ROOT/'originals'/name).read_bytes()).hexdigest() for name in ['omarchy-agent','omarchy-default-agent','omarchy-launch-tui']})
