import hashlib
import json
import pathlib
import tarfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAME="cpython-3.11.18+20261201-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz"
expected="7fd4150a294393de06f419a5b4f4b76ade73ca6f8e976efc3363e7fe5a2044b2"
archive=ROOT/"assets"/NAME
actual=hashlib.sha256(archive.read_bytes()).hexdigest()
assert actual==expected
verified=[]
with tarfile.open(archive,"r:gz") as tar:
    for member in tar.getmembers():
        path=pathlib.PurePosixPath(member.name)
        if len(path.parts)<3 or path.parts[1] not in ("bin","lib") or member.isdir():
            continue
        target=ROOT/"guest-assets"/"python311"/pathlib.Path(*path.parts[1:])
        reference=tar.extractfile(member).read()
        assert target.is_file(), member.name
        assert target.read_bytes()==reference, member.name
        verified.append({"path":"/".join(path.parts[1:]),"sha256":hashlib.sha256(reference).hexdigest()})
with (ROOT/"validation"/"python311-verification.json").open("x",encoding="utf-8") as output:
    json.dump({"version":"3.11.18","archive":NAME,"archive_sha256":actual,"scope":"Complete bin and lib runtime; terminal database is not used for benchmarks","files":verified},output,indent=2)
print(json.dumps({"runtime_files_verified":len(verified),"version":"3.11.18","archive_sha256":actual}))
