import json, os, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8',newline='\n')
name=sys.argv[1];args=sys.argv[2:]
case=Path(os.environ['FIXTURE_CASE_WIN'])
def record(kind, extra=None):
    value={'kind':kind,'argv':args, 'cwd':os.getcwd()}
    if extra:value.update(extra)
    with (case/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(value,ensure_ascii=False)+'\n')
if name=='journalctl':
    sys.stdout.write((case/'journal.jsonl').read_text(encoding='utf-8'))
elif name=='jq':
    value=json.loads(sys.stdin.read()); expression=args[-1]
    if 'COREDUMP_COMM' in expression:
        fields=['MESSAGE_ID','_UID','COREDUMP_COMM','COREDUMP_PID','COREDUMP_EXE','COREDUMP_SIGNAL_NAME','USER_UNIT','__REALTIME_TIMESTAMP','COREDUMP_TIMESTAMP']
        def field(v):
            if not isinstance(v,str):return '-'
            v=v.replace('\t','').replace('\r','').replace('\n','')
            return v or '-'
        print('\t'.join(field(value.get(k)) for k in fields))
    elif expression.startswith('.'):
        key=expression.split()[0][1:];v=value.get(key,'')
        print(str(v).lower() if isinstance(v,bool) else v)
    else:raise SystemExit('Unimplemented fixture jq expression')
elif name=='omarchy-launch-tui':record('launch')
elif name=='omarchy-notification-send':
    previous=[]
    if (case/'events.jsonl').exists():previous=[json.loads(x) for x in (case/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    fail=os.environ.get('FIXTURE_FAIL_FIRST_SEND')=='1' and not any(x['kind']=='notification' for x in previous)
    record('notification',{'delivered':not fail})
    raise SystemExit(1 if fail else 0)
elif name=='omarchy-notification-wait':pass
elif name=='omarchy-toggle-enabled':raise SystemExit(1)
elif name=='omarchy-default-agent':print(os.environ.get('FIXTURE_AGENT','codex'))
elif name=='omarchy-agent-account-home':print('')
elif name=='omarchy-cmd-missing':raise SystemExit(1 if os.environ.get('FIXTURE_INSTALLED','yes')=='yes' else 0)
elif name=='omarchy-shell':record('panel')
elif name=='wl-copy':record('clipboard',{'text':sys.stdin.read()})
elif name=='omarchy-i18n':print(' '.join(args))
elif name=='coredumpctl':
    if os.environ.get('FIXTURE_CORE_MISSING')=='1':raise SystemExit(1)
    print('Thu 2026-12-03 14:00:00 CST 4242 fixture 11 present /usr/bin/demo-app')
else:raise SystemExit('Unexpected boundary '+name)
