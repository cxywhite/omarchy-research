import pathlib,sys,json,urllib.request
ROOT=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(ROOT))
from desktop_test import close,context
from lab import run,write
close('mini')
prompt='-边界检查 "double quoted" \'single quoted\' spaces; $(printf SHOULD_NOT_RUN). Reply only OMARCHY_PROTOCOL_OK.'
results=[]
for name in ['cline','aider','mini']:
    p,env,state=context(name)
    record=run(name+'-adapted-inline',[str(ROOT/'adapted-bin/omarchy-agent'),'--inline','--prompt',prompt],env,p/'work',timeout=75,stdin='')
    last=json.loads((p/'argv.jsonl').read_text().splitlines()[-1])
    expected=prompt if name=='cline' else ('--message=' if name=='aider' else '--task=')+prompt
    preserved=expected in last['argv']
    ok=record['exit_code']==0 and 'OMARCHY_PROTOCOL_OK' in record['stdout'] and preserved
    detail={'agent':name,'exit_code':record['exit_code'],'prompt_preserved':preserved,'marker_present':'OMARCHY_PROTOCOL_OK' in record['stdout'],'actual_argv':last['argv'],'passed':ok}
    if name=='mini':
        path=p/'home/.config/mini-swe-agent/last_mini_run.traj.json'
        if path.exists():
            traj=json.loads(path.read_text());detail['trajectory_exit_status']=traj.get('info',{}).get('exit_status')
            detail['executed_actions']=[m['extra'] for m in traj.get('messages',[]) if m.get('role')=='tool']
            detail['passed']=ok and detail['trajectory_exit_status']=='Submitted'
    results.append(detail)
    print('INTEGRATION_RESULT',json.dumps(detail,ensure_ascii=False,indent=2))
write(ROOT/'evidence/integration-results.json',json.dumps(results,ensure_ascii=False,indent=2))
url=json.loads((ROOT/'evidence/provider-ready.json').read_text())['url']
with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url+'/__events') as r:events=json.load(r)
write(ROOT/'evidence/provider-events-final.json',json.dumps(events,indent=2))
print('ALL_INTEGRATION_CASES_PASSED',all(r['passed'] for r in results))
run('restore-original-workspace',['hyprctl','eval','hl.dispatch(hl.dsp.focus({workspace='+str(state['original_workspace'])+'}))'],env,p/'work')
