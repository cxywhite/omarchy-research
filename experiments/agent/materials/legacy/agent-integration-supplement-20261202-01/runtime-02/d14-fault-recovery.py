import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
def semantic(agent,result):
    text=result['stdout'];status=None;answer=None
    if agent in ['opencode','cline']:
        lines=[]
        for line in text.splitlines():
            try:lines.append(json.loads(line))
            except json.JSONDecodeError:pass
        if agent=='opencode':
            answer=''.join(d.get('part',{}).get('text','') for d in lines if d.get('type')=='text')
            errors=[d for d in lines if d.get('type')=='error']
            status='completed' if any(d.get('type')=='step_finish' and d.get('part',{}).get('reason')=='stop' for d in lines) and not errors else 'error-or-incomplete'
        else:
            finals=[d for d in lines if d.get('type')=='run_result']
            if finals:status=finals[-1].get('finishReason');answer=finals[-1].get('text')
    else:
        import re
        for match in re.finditer(r'(?m)^\{',text):
            try:
                value,end=json.JSONDecoder().raw_decode(text[match.start():])
                if 'metadata' not in value or 'messages' not in value:continue
                status=value['metadata'].get('status')
                answer=''.join(c.get('text','') for m in value['messages'] if m.get('role')=='assistant' for c in m.get('content',[]) if c.get('type')=='text')
            except json.JSONDecodeError:pass
    return {'status':status,'answer_marker':MARKER in (answer or ''),'success':result['exit_code']==0 and status=='completed' and MARKER in (answer or '')}
rows=[]
for agent in ['opencode','goose','cline']:
    for mode in ['401','429_once','timeout_once','malformed_once']:
        label='fault-'+agent+'-'+mode.replace('_','-')
        p,env,argv=prepare(agent,label,scenario=mode)
        instruction='Reply with the standard integration success marker. Do not call tools.'
        failure=run(label,argv+[instruction],env,p/'work',timeout=70)
        events=capture(p,'fault-requests.json')
        first=semantic(agent,failure)
        first.update({'exit_code':failure['exit_code'],'timed_out':failure['timed_out'],'elapsed_seconds':failure['elapsed_seconds'],'statuses':[e.get('status','in_flight') for e in events],'request_count':len(events)})
        api('/__scenario?case='+p.name+'&mode=baseline')
        recovery=run(label+'-recovered',argv+[instruction],env,p/'work',timeout=65)
        combined=capture(p,'recovery-requests.json');later=[e for e in combined if e['scenario']=='baseline']
        restored=semantic(agent,recovery);restored.update({'exit_code':recovery['exit_code'],'elapsed_seconds':recovery['elapsed_seconds'],'statuses':[e.get('status','in_flight') for e in later],'request_count':len(later)})
        row={'agent':agent,'scenario':mode,'first':first,'recovery':restored}
        rows.append(row);write(ROOT/'evidence'/(label+'-result.json'),json.dumps(row,indent=2));print('FAULT_RESULT',json.dumps(row))
write(ROOT/'evidence/fault-matrix-results.json',json.dumps(rows,indent=2))
