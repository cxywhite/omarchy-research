"""Offline function-level probe; does not start AgentOS or execute skill scripts."""
from pathlib import Path
import ast, hashlib, json, sys, types

ROOT=Path(r'/workspace\deliverables\2026-12-03')
WORK=ROOT/'analysis/skills-comparison'
SOURCE=ROOT/'supporting-materials/source-agent-revision/peer-repos/agno-v3.1.12/libs/agno/agno/skills'
FIXTURES=WORK/'evidence/agno-reload/fixtures-without-validation'
assert not FIXTURES.exists(), 'Existing test evidence must be preserved'

def create(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data)
    assert path.read_bytes()==data

module=types.ModuleType('isolated_agno_skills_probe')
sys.modules[module.__name__]=module
scope=module.__dict__
scope['log_debug']=lambda *args,**kwargs:None
scope['log_warning']=lambda *args,**kwargs:None
sources=[]
for relative in ['errors.py','skill.py','loaders/base.py','validator.py','loaders/local.py']:
    path=SOURCE/relative
    raw=path.read_bytes();tree=ast.parse(raw.decode('utf-8'),filename=str(path))
    # Bind the actual source classes in one isolated namespace. Only Agno
    # dependency imports are omitted; their source implementations are loaded above.
    tree.body=[node for node in tree.body if not(isinstance(node,ast.ImportFrom) and (node.module or '').startswith('agno.'))]
    exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),scope)
    sources.append({'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'mode':'original bodies; Agno imports bound in isolated namespace'})
path=SOURCE/'agent_skills.py';raw=path.read_bytes();tree=ast.parse(raw.decode('utf-8'),filename=str(path))
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Skills')
methods={'__init__','_load_skills','reload','get_skill','get_skill_names'}
cls.body=[n for n in cls.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in methods]
exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),str(path),'exec'),scope)
sources.append({'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'mode':'original selected class methods','methods':sorted(methods)})

def skill(tree,name):
    p=FIXTURES/tree/name/'SKILL.md'
    create(p,f'---\nname: {name}\ndescription: Offline synthetic reload fixture for {name}.\n---\nRead the synthetic {name} note.\n'.encode('utf-8'))

LocalSkills=scope['LocalSkills'];Skills=scope['Skills']
skill('tree-a','alpha')
collection=Skills(loaders=[LocalSkills(str(FIXTURES/'tree-a'),validate=False)])
rows=[]
def check(case,expected):
    names=sorted(collection.get_skill_names())
    assert names==expected,(case,names,expected)
    rows.append({'case':case,'loaded_skills':names,'expected':expected,'result':'pass'})
check('initial_load',['alpha'])
skill('tree-a','beta')
check('add_directory_before_reload',['alpha'])
collection.reload()
check('explicit_reload_discovers_new_skill',['alpha','beta'])
skill('tree-b','gamma')
collection.loaders=[LocalSkills(str(FIXTURES/'tree-b'),validate=False)]
collection.reload()
check('configured_path_switch_then_reload',['gamma'])
result={'scope':'isolated original-source function probe; not AgentOS integration or model test','agno_commit':'9195f9e2a293c1997bf186f45fcdc3ff47520bf2','cases':rows,'source_files':sources,'validation_enabled':False,'logging':'no-op only','network_calls':0,'skill_scripts_executed':0,'source_files_modified':False}
create(WORK/'evidence/agno-reload/results-without-validation.json',json.dumps(result,ensure_ascii=False,indent=2).encode('utf-8'))
print(json.dumps(result,ensure_ascii=False))
