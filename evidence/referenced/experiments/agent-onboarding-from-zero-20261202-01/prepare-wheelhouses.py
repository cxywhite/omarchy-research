from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import urllib.request, json, hashlib, zipfile, threading, sys
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version, InvalidVersion
from packaging.specifiers import SpecifierSet
from packaging.tags import cpython_tags, compatible_tags
from pip._vendor.resolvelib import Resolver, AbstractProvider, BaseReporter

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "references/pypi"
WHEELS = ROOT / "artifacts/wheels"
CACHE.mkdir(exist_ok=True)
WHEELS.mkdir(exist_ok=True)
LOCK = threading.Lock()
ENV = {"implementation_name":"cpython", "implementation_version":"3.12.0", "os_name":"posix", "platform_machine":"x86_64", "platform_release":"7.0", "platform_system":"Linux", "platform_version":"", "python_full_version":"3.12.0", "platform_python_implementation":"CPython", "python_version":"3.12", "sys_platform":"linux", "extra":""}
PLATFORMS = [f"manylinux_2_{n}_x86_64" for n in range(42, 4, -1)] + ["manylinux2014_x86_64", "manylinux2010_x86_64", "manylinux1_x86_64", "linux_x86_64"]
TAGS = list(cpython_tags((3,12), abis=["cp312"], platforms=PLATFORMS)) + list(compatible_tags((3,12), interpreter="cp312", platforms=PLATFORMS))
RANK = {t:i for i,t in enumerate(TAGS)}

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"Omarchy-isolated-agent-study"}), timeout=120) as r:
        return r.read()

def save(path, data):
    if path.exists():
        assert path.read_bytes() == data
        return
    with path.open("xb") as f: f.write(data)
    assert path.read_bytes() == data

@lru_cache(maxsize=None)
def metadata(name, version=""):
    name = canonicalize_name(name)
    p = CACHE / (name + ("-" + version if version else "-all") + ".json")
    if p.exists(): return json.loads(p.read_bytes())
    url = f"https://pypi.org/pypi/{name}/" + (version + "/" if version else "") + "json"
    raw = fetch(url)
    with LOCK: save(p, raw)
    return json.loads(raw)

def relevant(req, extras=()):
    return req.marker is None or any(req.marker.evaluate(dict(ENV, extra=e)) for e in ("", *extras))

def wheel_for(obj):
    options=[]
    for f in obj["urls"]:
        if not f["filename"].endswith(".whl") or f.get("yanked"): continue
        if f.get("requires_python") and not SpecifierSet(f["requires_python"]).contains("3.12.0"): continue
        try: tags=parse_wheel_filename(f["filename"])[3]
        except ValueError: continue
        ranks=[RANK[t] for t in tags if t in RANK]
        if ranks: options.append((min(ranks), f["filename"], f))
    return min(options)[2] if options else None

PREFERRED={}
for raw in json.loads((ROOT/"references/aider-latest.json").read_bytes())["info"]["requires_dist"]:
    req=Requirement(raw)
    if relevant(req) and len(list(req.specifier)) == 1:
        s=next(iter(req.specifier))
        if s.operator == "==": PREFERRED[canonicalize_name(req.name)]=s.version
PREFERRED.update({"aider-chat":"0.86.2", "mini-swe-agent":"2.4.6"})

@dataclass(frozen=True)
class Candidate:
    name: str
    version: str
    extras: tuple=()

class Provider(AbstractProvider):
    def identify(self, requirement_or_candidate):
        r=requirement_or_candidate
        return canonicalize_name(r.name) + ("["+",".join(sorted(r.extras))+"]" if r.extras else "")
    def get_preference(self, identifier, resolutions, candidates, information, backtrack_causes):
        reqs=[i.requirement for i in information[identifier]]
        return (not any(any(s.operator=="==" for s in r.specifier) for r in reqs), identifier)
    def find_matches(self, identifier, requirements, incompatibilities):
        return lambda: self._find_matches(identifier, requirements, incompatibilities)
    def _find_matches(self, identifier, requirements, incompatibilities):
        reqs=list(requirements[identifier]); bad=set(incompatibilities[identifier])
        name=canonicalize_name(reqs[0].name); extras=tuple(sorted(reqs[0].extras))
        def valid(v): return all(r.specifier.contains(v, prereleases=False) for r in reqs)
        exact=[s.version for r in reqs for s in r.specifier if s.operator=="==" and "*" not in s.version]
        if exact: versions=list(dict.fromkeys(exact))
        else:
            project=metadata(name)
            versions=[]
            for v in project["releases"]:
                try: parsed=Version(v)
                except InvalidVersion: continue
                if not parsed.is_prerelease and not parsed.is_devrelease: versions.append(v)
            versions.sort(key=Version, reverse=True)
            preferred=PREFERRED.get(name)
            if preferred in versions: versions.remove(preferred); versions.insert(0,preferred)
        for v in versions:
            if not valid(v): continue
            candidate=Candidate(name,v,extras)
            if candidate in bad: continue
            obj=metadata(name,v)
            rp=obj["info"].get("requires_python")
            if rp and not SpecifierSet(rp).contains("3.12.0"): continue
            if wheel_for(obj): yield candidate
    def is_satisfied_by(self, requirement, candidate):
        return self.identify(requirement)==self.identify(candidate) and requirement.specifier.contains(candidate.version, prereleases=False)
    def get_dependencies(self, candidate):
        obj=metadata(candidate.name,candidate.version)
        deps=[Requirement(r) for r in obj["info"].get("requires_dist") or []]
        deps=[r for r in deps if relevant(r,candidate.extras)]
        if candidate.extras: deps.append(Requirement(candidate.name+"=="+candidate.version))
        return deps

def download(candidate):
    obj=metadata(candidate.name,candidate.version)
    wheel=wheel_for(obj)
    p=WHEELS/wheel["filename"]
    data=p.read_bytes() if p.exists() else fetch(wheel["url"])
    assert hashlib.sha256(data).hexdigest()==wheel["digests"]["sha256"], wheel["filename"]
    with LOCK: save(p,data)
    return {"name":candidate.name,"version":candidate.version,"filename":wheel["filename"],"url":wheel["url"],"sha256":wheel["digests"]["sha256"],"bytes":len(data)}

def build(label, requirement):
    print("RESOLVE",label,requirement,flush=True)
    resolved=Resolver(Provider(),BaseReporter()).resolve([Requirement(requirement)],max_rounds=1000)
    candidates={c.name:c for c in resolved.mapping.values()}
    print("RESOLVED",label,len(candidates),flush=True)
    with ThreadPoolExecutor(max_workers=8) as pool: records=list(pool.map(download,candidates.values()))
    records.sort(key=lambda r:r["name"])
    path=ROOT/"artifacts"/(label+"-wheels.zip")
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_STORED) as z:
        for r in records: z.write(WHEELS/r["filename"],r["filename"])
        z.writestr("manifest.json",json.dumps(records,indent=2))
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        assert json.loads(z.read("manifest.json"))==records
    save(ROOT/"artifacts"/(label+"-manifest.json"),json.dumps(records,indent=2).encode())
    print("BUNDLE",json.dumps({"agent":label,"packages":len(records),"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}),flush=True)

if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=8) as pool: list(pool.map(lambda pair:metadata(*pair),PREFERRED.items()))
    for name,requirement in [("aider","aider-chat==0.86.2"),("mini","mini-swe-agent==2.4.6")]:
        if len(sys.argv)==1 or name in sys.argv[1:]: build(name,requirement)
