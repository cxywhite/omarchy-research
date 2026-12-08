from pathlib import Path
import subprocess,os,json,hashlib,time,sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path('<workspace>'); B=ROOT/'experiments/system-followup-2026-12-06'
RUN=B/'evidence/migration-run-01';RUN.mkdir(parents=True,exist_ok=False)
SOURCE=ROOT/'deliverables/2026-12-04/system-comparison/sources/omarchy/bin/omarchy-migrate'
BASH='D:/App/Git/bin/bash.exe'
def write(p,s):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x',encoding='utf-8',newline='\n') as f:f.write(s)
def posix(p):return '/'+str(p)[0].lower()+str(p)[2:].replace('\\','/')
raw=SOURCE.read_bytes();copy=RUN/'source/omarchy-migrate';write(copy,raw.decode().replace('\r\n','\n'))
stubs=RUN/'stubs'
write(stubs/'omarchy-i18n','#!/bin/bash\nprintf "%s\\n" "$*"\n')
write(stubs/'omarchy-notification-dismiss','#!/bin/bash\nprintf "dismiss:%s\\n" "$*" >> "$CASE_ROOT/notifications.log"\n')
probe=subprocess.run([BASH,'--noprofile','--norc','-c','test ! -e /var/lib/pacman/db.lck'],capture_output=True,timeout=10)
assert probe.returncode==0
cases=[]
for ident,mode in [('MR01','success'),('MR02','before'),('MR03','partial-append'),('MR04','partial-idempotent'),('MR05','deferred'),('MR06','old-state'),('MR07','fresh-state')]:
 d=RUN/ident;d.mkdir();src=d/'omarchy/migrations';state=d/'state';state.mkdir()
 header='#!/bin/bash\nset -euo pipefail\n'
 write(src/'010-a.sh',header+'printf "A\\n" >> "$CASE_ROOT/executions.log"\nif [[ ! -f "$CASE_ROOT/config-a" ]]; then printf "A-config\\n" > "$CASE_ROOT/config-a"; fi\n')
 body='printf "B\\n" >> "$CASE_ROOT/executions.log"\n'
 if mode in ['before','deferred']:
  body+='[[ -f "$CASE_ROOT/dependency-ready" ]] || exit '+('75' if mode=='deferred' else '42')+'\n'
 if mode=='partial-append':
  body+='printf "B-config\\n" >> "$CASE_ROOT/config-b"\n[[ -f "$CASE_ROOT/dependency-ready" ]] || exit 42\n'
 elif mode=='partial-idempotent':
  body+='if [[ ! -f "$CASE_ROOT/config-b" ]]; then printf "B-config\\n" > "$CASE_ROOT/config-b"; fi\n[[ -f "$CASE_ROOT/dependency-ready" ]] || exit 42\n'
 else:body+='if [[ ! -f "$CASE_ROOT/config-b" ]]; then printf "B-config\\n" > "$CASE_ROOT/config-b"; fi\n'
 write(src/'020-b.sh',header+body)
 write(src/'030-c.sh',header+'printf "C\\n" >> "$CASE_ROOT/executions.log"\nif [[ ! -f "$CASE_ROOT/config-c" ]]; then printf "C-config\\n" > "$CASE_ROOT/config-c"; fi\n')
 if mode=='old-state':
  for n in ['010-a.sh','020-b.sh','030-c.sh']:write(state/n,'completed-in-newer-system\n')
 env=os.environ.copy();env.update({'OMARCHY_PATH':posix(d/'omarchy'),'OMARCHY_MIGRATION_STATE':posix(state),'CASE_ROOT':posix(d),'PATH':str(stubs)+';D:/App/Git/usr/bin;D:/App/Git/bin;'+env.get('PATH','')})
 rounds=[]
 for iteration in [1,2]:
  if iteration==2 and mode in ['before','deferred','partial-append','partial-idempotent']:write(d/'dependency-ready','ready\n')
  start=time.monotonic();r=subprocess.run([BASH,'--noprofile','--norc',posix(copy)],env=env,capture_output=True,timeout=25)
  record={'iteration':iteration,'exit_code':r.returncode,'seconds':time.monotonic()-start,'stdout':r.stdout.decode('utf-8','replace'),'stderr':r.stderr.decode('utf-8','replace'),'markers':sorted(p.name for p in state.iterdir()),'config':{p.name:p.read_text() for p in sorted(d.glob('config-*'))},'executions':(d/'executions.log').read_text().splitlines() if (d/'executions.log').exists() else []}
  write(d/f'round-{iteration}.json',json.dumps(record,ensure_ascii=False,indent=2));rounds.append(record)
 expected_first=42 if mode in ['before','partial-append','partial-idempotent'] else 0
 expected_exec={'success':['A','B','C'],'before':['A','B','B','C'],'deferred':['A','B','B','C'],'partial-append':['A','B','B','C'],'partial-idempotent':['A','B','B','C'],'old-state':[],'fresh-state':['A','B','C']}[mode]
 checks={'first_exit':rounds[0]['exit_code']==expected_first,'second_exit':rounds[1]['exit_code']==0,'execution_order':rounds[1]['executions']==expected_exec,'marker_count':len(rounds[1]['markers'])==3}
 if mode=='partial-append':checks['duplicate_content']=rounds[1]['config'].get('config-b')=='B-config\nB-config\n'
 if mode=='partial-idempotent':checks['single_content']=rounds[1]['config'].get('config-b')=='B-config\n'
 if mode=='old-state':checks['configuration_missing']=not rounds[1]['config']
 if mode in ['before','deferred','partial-append','partial-idempotent']:checks['no_later_migration_first_run']=rounds[0]['markers']==['010-a.sh']
 cases.append({'id':ident,'mode':mode,'rounds':rounds,'checks':checks,'all_checks':all(checks.values())})
result={'source':str(SOURCE.relative_to(ROOT)),'source_sha256':hashlib.sha256(raw).hexdigest(),'execution_copy_sha256':hashlib.sha256(copy.read_bytes()).hexdigest(),'adaptation':'CRLF to LF in new source copy; translation and notification commands are recording stubs; original migration control flow unchanged','bash':BASH,'cases':cases}
write(RUN/'results.json',json.dumps(result,ensure_ascii=False,indent=2))
assert SOURCE.read_bytes()==raw
print(json.dumps({'cases':len(cases),'calls':14,'all_checks':all(c['all_checks'] for c in cases),'summary':[{k:c[k] for k in ['id','mode','checks']} for c in cases]},ensure_ascii=False,indent=2))