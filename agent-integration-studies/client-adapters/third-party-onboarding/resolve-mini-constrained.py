from pathlib import Path
import importlib.util,sys,json,zipfile,hashlib
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('onboarding_wheels',R/'prepare-wheelhouses.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
requirements=[m.Requirement('mini-swe-agent==2.4.6')]
obj=m.metadata('mini-swe-agent','2.4.6')
for raw in obj['info']['requires_dist']:
    req=m.Requirement(raw);name=m.canonicalize_name(req.name)
    if m.relevant(req) and name in m.PREFERRED:
        requirements.append(m.Requirement(name+'=='+m.PREFERRED[name]))
print('CONSTRAINTS',[str(r) for r in requirements],flush=True)
class Reporter(m.BaseReporter):
    def rejecting_candidate(self,criterion,candidate):
        print('REJECT',candidate,'requirements',[(str(i.requirement),str(i.parent)) for i in criterion.information],flush=True)
result=m.Resolver(m.Provider(),Reporter()).resolve(requirements,max_rounds=500)
candidates={c.name:c for c in result.mapping.values()}
print('RESOLVED',len(candidates),flush=True)
with ThreadPoolExecutor(max_workers=8) as pool:records=list(pool.map(m.download,candidates.values()))
records.sort(key=lambda r:r['name'])
p=R/'artifacts/mini-wheels.zip'
with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_STORED) as z:
    for record in records:z.write(m.WHEELS/record['filename'],record['filename'])
    z.writestr('manifest.json',json.dumps(records,indent=2))
with zipfile.ZipFile(p) as z:assert z.testzip() is None
m.save(R/'artifacts/mini-manifest.json',json.dumps(records,indent=2).encode())
print('BUNDLE',json.dumps({'agent':'mini','packages':len(records),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}),flush=True)
