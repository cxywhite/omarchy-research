from pathlib import Path
import urllib.request,json,hashlib,concurrent.futures,inspect
ROOT=Path(__file__).resolve().parent
urls={
"cline-latest":"https://registry.npmjs.org/cline/latest",
"aider-latest":"https://pypi.org/pypi/aider-chat/json",
"mini-latest":"https://pypi.org/pypi/mini-swe-agent/json",
}
def fetch(item):
    name,url=item
    req=urllib.request.Request(url,headers={"User-Agent":"Omarchy-agent-onboarding-research"})
    with urllib.request.urlopen(req,timeout=35) as r:data=r.read(25*1024*1024)
    obj=json.loads(data)
    path=ROOT/"references"/(name+".json")
    with path.open("xb") as f:f.write(data)
    assert path.read_bytes()==data
    if name=="cline-latest":
        summary={k:obj.get(k) for k in ["name","version","bin","optionalDependencies","dependencies","engines","scripts","dist"]}
    else:
        summary={k:obj["info"].get(k) for k in ["name","version","requires_python","requires_dist"]}
        summary["wheels"]=[{k:x.get(k) for k in ["filename","url","digests","size"]} for x in obj["urls"] if x["filename"].endswith(".whl")]
    return {"name":name,"url":url,"sha256":hashlib.sha256(data).hexdigest(),"summary":summary}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(fetch,urls.items()))
for result in results:print(json.dumps(result,ensure_ascii=True),flush=True)
p=ROOT/"metadata-summary.json"
with p.open("x",encoding="utf-8") as f:json.dump(results,f,ensure_ascii=False,indent=2)
assert json.loads(p.read_text(encoding="utf-8"))==results
import packaging
from pip._vendor import resolvelib
print("RESOLVER_LIBRARIES",packaging.__version__,resolvelib.__version__)
print("PROVIDER_METHODS",{name:str(inspect.signature(getattr(resolvelib.AbstractProvider,name))) for name in ["find_matches","get_preference","is_satisfied_by","get_dependencies","identify"]})
