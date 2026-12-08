import hashlib
import io
import json
import pathlib
import posixpath
import tarfile
import urllib.request
import zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
with urllib.request.urlopen("https://pypi.org/pypi/pbs-installer/2026.12.1/json",timeout=30) as response:
    meta=json.load(response)
wheel=next(x for x in meta["urls"] if x["filename"].endswith(".whl"))
with urllib.request.urlopen(wheel["url"],timeout=30) as response:
    raw=response.read()
assert hashlib.sha256(raw).hexdigest()==wheel["digests"]["sha256"]
with (ROOT/"assets"/wheel["filename"]).open("xb") as output:
    output.write(raw)
versions=json.loads(zipfile.ZipFile(io.BytesIO(raw)).read("pbs_installer/versions.json"))
candidates=[f for entry in versions for f in entry["files"] if f["filename"].startswith("cpython-3.11.") and f["platform"]=="linux" and f["arch"]=="x86_64" and f["install_only"] and "unknown-linux-gnu" in f["filename"]]
chosen=max(candidates,key=lambda f:tuple(int(x) for x in f["filename"].split("+")[0].removeprefix("cpython-").split(".")))
print(json.dumps(chosen),flush=True)
archive=ROOT/"assets"/chosen["filename"]
sha=hashlib.sha256()
with urllib.request.urlopen(chosen["url"],timeout=60) as response, archive.open("xb") as output:
    while chunk:=response.read(1024*1024):
        output.write(chunk)
        sha.update(chunk)
if sha.hexdigest()!=chosen["sha256"]:
    raise ValueError("Interpreter checksum mismatch")
target=ROOT/"guest-assets"/"python311"
target.mkdir(exist_ok=False)
with tarfile.open(archive,"r:gz") as tar:
    members={m.name.rstrip("/"):m for m in tar.getmembers()}
    def materialize(member, seen=()):
        if member.name in seen:
            raise ValueError("Cyclic archive link")
        if member.isfile():
            return tar.extractfile(member).read()
        if member.issym() or member.islnk():
            path=posixpath.normpath(posixpath.join(posixpath.dirname(member.name),member.linkname) if member.issym() else member.linkname)
            if not path.startswith("python/"):
                raise ValueError("Archive link leaves runtime root")
            return materialize(members[path],seen+(member.name,))
        raise ValueError("Unsupported archive entry: "+member.name)
    for member in members.values():
        path=pathlib.PurePosixPath(member.name)
        if path.is_absolute() or ".." in path.parts or path.parts[0]!="python":
            raise ValueError("Unsafe archive path")
        destination=target.joinpath(*path.parts[1:])
        if member.isdir():
            destination.mkdir(parents=True,exist_ok=True)
        else:
            destination.parent.mkdir(parents=True,exist_ok=True)
            with destination.open("xb") as output:
                output.write(materialize(member))
with (ROOT/"validation"/"python311-verification.json").open("x",encoding="utf-8") as output:
    json.dump({"source":chosen,"verified_sha256":sha.hexdigest(),"links_materialized_as_copies":True},output,indent=2)
print("Fixed interpreter bundle verified and created",flush=True)
