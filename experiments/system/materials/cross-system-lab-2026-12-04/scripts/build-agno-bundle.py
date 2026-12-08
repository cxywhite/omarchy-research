"""Resolve Linux wheels and unpack to a new read-only guest bundle; no installer."""
import concurrent.futures
import email
import hashlib
import json
import pathlib
import shutil
import sys
import time
import tomllib
import urllib.request
import zipfile
from collections import defaultdict, deque
from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.tags import cpython_tags, compatible_tags
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version, InvalidVersion

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
SOURCE = WORKSPACE / "deliverables/2026-12-03/supporting-materials/source-agent-revision/peer-repos/agno-v3.1.12/libs/agno"
TARGET = ROOT / "guest-assets" / "agno-py314"
TARGET.mkdir(parents=True, exist_ok=True)
if any(TARGET.iterdir()):
    raise FileExistsError("Preserving existing populated bundle")
WHEELS = ROOT / "assets" / "agno-wheels"
WHEELS.mkdir(exist_ok=True)
if any(WHEELS.iterdir()):
    raise FileExistsError("Inspect existing downloads before continuing")
META = ROOT / "sources" / "pypi-agno"
META.mkdir(exist_ok=True)
env = default_environment()
env.update({"implementation_name":"cpython", "implementation_version":"3.14.10", "os_name":"posix", "platform_machine":"x86_64", "platform_python_implementation":"CPython", "platform_release":"7.3.6-arch1-2", "platform_system":"Linux", "platform_version":"", "python_full_version":"3.14.10", "python_version":"3.14", "sys_platform":"linux"})
platforms = [f"manylinux_2_{n}_x86_64" for n in range(44,4,-1)] + ["manylinux2014_x86_64","manylinux2010_x86_64","manylinux1_x86_64","linux_x86_64"]
tags = list(cpython_tags((3,14), platforms=platforms)) + list(compatible_tags((3,14), interpreter="cp314", platforms=platforms))
rank = {tag: i for i,tag in enumerate(tags)}
cache = {}

def metadata(name, version=None):
    key = name + ("-" + version if version else "-index")
    if key not in cache:
        prior = META / (key + ".json")
        if prior.exists():
            cache[key] = json.loads(prior.read_text())
            return cache[key]
        url = "https://pypi.org/pypi/" + name + ("/" + version if version else "") + "/json"
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=30) as response:
                    cache[key] = json.load(response)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(1)
        with (META / (key + ".json")).open("x", encoding="utf-8") as output:
            json.dump(cache[key], output)
    return cache[key]

def wheel_for(files):
    matches = []
    for f in files:
        if f.get("yanked") or not f["filename"].endswith(".whl"):
            continue
        if f.get("requires_python") and Version("3.14.10") not in SpecifierSet(f["requires_python"]):
            continue
        try:
            available = parse_wheel_filename(f["filename"])[3]
        except Exception:
            continue
        scores = [rank[t] for t in available if t in rank]
        if scores:
            matches.append((min(scores), f["filename"], f))
    return min(matches, key=lambda x:x[:2])[2] if matches else None

def choose(name, specifications):
    spec = SpecifierSet(",".join(sorted(specifications)))
    index = metadata(name)
    versions = []
    for value in index["releases"]:
        try:
            v = Version(value)
        except InvalidVersion:
            continue
        if not v.is_devrelease and spec.contains(v, prereleases=True):
            versions.append(v)
    ordered = sorted((v for v in versions if not v.is_prerelease), reverse=True) + sorted((v for v in versions if v.is_prerelease), reverse=True)
    for version in ordered:
        candidate = wheel_for(index["releases"][str(version)])
        if candidate:
            data = metadata(name, str(version))
            return str(version), candidate, data["info"].get("requires_dist") or []
    raise RuntimeError("No compatible wheel for " + name + " " + str(spec))

project = tomllib.loads((SOURCE / "pyproject.toml").read_text())["project"]
roots = project["dependencies"][:]
for extra in ("os", "openai", "scheduler"):
    roots.extend(project["optional-dependencies"][extra])
requirements = defaultdict(set)
extras = defaultdict(set)
selected = {}
queue = deque(Requirement(x) for x in roots)
while queue:
    req = queue.popleft()
    if req.marker and not req.marker.evaluate({**env, "extra":""}):
        continue
    name = canonicalize_name(req.name)
    if name == "agno":
        if Version(project["version"]) not in req.specifier:
            raise RuntimeError("Local Agno does not satisfy " + str(req))
        continue
    requirements[name].add(str(req.specifier))
    before = set(extras[name])
    extras[name].update(req.extras)
    current = selected.get(name)
    combined = SpecifierSet(",".join(requirements[name]))
    if current and Version(current[0]) in combined and before == extras[name]:
        continue
    chosen = choose(name, requirements[name])
    selected[name] = chosen
    print("Resolved " + name + "==" + chosen[0], flush=True)
    for text in chosen[2]:
        dependency = Requirement(text)
        if dependency.marker and not any(dependency.marker.evaluate({**env,"extra":extra}) for extra in extras[name] | {""}):
            continue
        dependency.marker = None
        queue.append(dependency)

def download(item):
    name, (version, artifact, deps) = item
    destination = WHEELS / artifact["filename"]
    digest = hashlib.sha256()
    with urllib.request.urlopen(artifact["url"], timeout=60) as response, destination.open("xb") as output:
        while chunk := response.read(1024 * 1024):
            output.write(chunk)
            digest.update(chunk)
    if digest.hexdigest() != artifact["digests"]["sha256"]:
        raise ValueError("Wheel checksum mismatch: " + name)
    print("Verified " + name, flush=True)
    return {"name":name,"version":version,"wheel":destination.name,"url":artifact["url"],"sha256":digest.hexdigest(),"requires_dist":deps}

with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    lock = list(pool.map(download, selected.items()))

def exclusive_copy(raw, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() == raw:
            return
        raise FileExistsError("Conflicting wheel file: " + str(path.relative_to(TARGET)))
    with path.open("xb") as output:
        output.write(raw)

for record in lock:
    with zipfile.ZipFile(WHEELS / record["wheel"]) as wheel:
        for member in wheel.infolist():
            if member.is_dir():
                continue
            path = pathlib.PurePosixPath(member.filename)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("Unsafe wheel path")
            parts = list(path.parts)
            if parts[0].endswith(".data"):
                if len(parts) > 2 and parts[1] in ("purelib","platlib"):
                    parts = parts[2:]
                else:
                    continue
            exclusive_copy(wheel.read(member), TARGET.joinpath(*parts))
for path in (SOURCE / "agno").rglob("*"):
    if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
        exclusive_copy(path.read_bytes(), TARGET / path.relative_to(SOURCE))
exclusive_copy(("Metadata-Version: 2.1\nName: agno\nVersion: " + project["version"] + "\n").encode(), TARGET / ("agno-" + project["version"] + ".dist-info") / "METADATA")
with (ROOT / "validation" / "agno-dependency-lock.json").open("x", encoding="utf-8") as output:
    json.dump({"python":"3.14.10", "platform":"linux-x86_64", "source_version":project["version"], "source_commit":"9195f9e2a293c1997bf186f45fcdc3ff47520bf2", "packages":lock}, output, indent=2)
print(json.dumps({"status":"bundle-created","packages":len(lock),"bytes":sum(x.stat().st_size for x in TARGET.rglob("*") if x.is_file())}), flush=True)
