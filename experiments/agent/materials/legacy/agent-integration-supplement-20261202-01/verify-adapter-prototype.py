from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'adapter-component-results'
assert not OUT.exists();OUT.mkdir()
core=ROOT/'adapter-prototype.py'
core_before=hashlib.sha256(core.read_bytes()).hexdigest()
descriptions=[
 {'name':'cline','interactive':['cline','--plan','--tui'],'prompted':['cline','--plan','--','{prompt}']},
 {'name':'aider','interactive':['aider'],'prompted':['aider','--message={prompt}']},
 {'name':'mini','interactive':['mini'],'prompted':['mini','--task={prompt}','--exit-immediately']},
]
prompts=[None,'普通测试','-boundary "double" \'single\' $(printf SHOULD_NOT_RUN)','line one\nline two']
records=[]

def check(description):
 p=OUT/(description['name']+'.json')
 with p.open('x',encoding='utf-8') as f:json.dump(description,f,ensure_ascii=False,indent=2)
 assert json.loads(p.read_text(encoding='utf-8'))==description
 for prompt in prompts:
  args=[sys.executable,'-B',str(core),'--descriptor',str(p)]
  if prompt is not None:args+=['--prompt='+prompt]
  result=subprocess.run(args,cwd=OUT,capture_output=True,text=True,encoding='utf-8',timeout=10)
  assert result.returncode==0,result.stderr
  actual=json.loads(result.stdout)['argv']
  template=description['interactive'] if prompt is None else description['prompted']
  expected=[part.replace('{prompt}',prompt or '') for part in template]
  assert actual==expected
  records.append({'agent':description['name'],'input_prompt':prompt,'command':args,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr,'argv_preserved':True})

for description in descriptions:check(description)
goose={'name':'goose','interactive':['goose','session'],'prompted':['goose','run','--interactive','--text','{prompt}']}
check(goose)
assert hashlib.sha256(core.read_bytes()).hexdigest()==core_before
summary={'environment':'Windows host','prototype_scope':'Argument construction only; no Agent process executed','agents':['cline','aider','mini','goose'],'cases_passed':len(records),'added_fourth_agent_by_one_descriptor':True,'core_unchanged_after_adding_goose':True,'core_sha256':core_before,'records':records}
with (OUT/'results.json').open('x',encoding='utf-8') as f:json.dump(summary,f,ensure_ascii=False,indent=2)
assert json.loads((OUT/'results.json').read_text(encoding='utf-8'))==summary
print(json.dumps({k:v for k,v in summary.items() if k!='records'},ensure_ascii=True,indent=2))
