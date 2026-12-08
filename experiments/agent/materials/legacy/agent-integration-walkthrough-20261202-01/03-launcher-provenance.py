import datetime,gzip,hashlib,json,pathlib,shlex,subprocess
def run(argv):
    print("$ "+shlex.join(argv))
    p=subprocess.run(argv,capture_output=True,text=True,timeout=15)
    print(p.stdout,end="");print(p.stderr,end="");print("EXIT_CODE:",p.returncode)
run(["pacman","-Qi","omarchy"])
run(["bash","--noprofile","--norc","-c","type -a omarchy-agent"])
run(["bash","-n","/usr/share/omarchy/bin/omarchy-agent"])
run(["bash","/usr/share/omarchy/bin/omarchy-agent","--agent","opencode"])
run(["bash","/usr/share/omarchy/bin/omarchy-agent","--check"])
base=pathlib.Path("/var/lib/pacman/local/omarchy-4.5.0-3")
mtree=base/"mtree"
if mtree.is_file():
    raw=mtree.read_bytes()
    text=gzip.decompress(raw).decode() if raw[:2]==b"\x1f\x8b" else raw.decode()
    for rel in ["usr/share/omarchy/bin/omarchy-agent","usr/share/omarchy/bin/omarchy-default-agent","usr/share/omarchy/version"]:
        path=pathlib.Path("/"+rel)
        records=[line for line in text.splitlines() if line.startswith("./"+rel+" ")]
        actual=hashlib.sha256(path.read_bytes()).hexdigest()
        print("PACKAGE_MANIFEST",rel,records)
        print("ACTUAL_SHA256",actual)
        print("MATCHES_PACKAGE",bool(records) and ("sha256digest="+actual) in records[0])
        print("MODIFIED_TIME",datetime.datetime.fromtimestamp(path.stat().st_mtime,datetime.timezone.utc).isoformat())
for path in [pathlib.Path("/var/cache/pacman/pkg/omarchy-4.5.0-3-x86_64.pkg.tar.zst"),pathlib.Path("/var/cache/pacman/pkg/omarchy-4.5.0-3-any.pkg.tar.zst")]:
    print("CACHED_PACKAGE",str(path),path.is_file())
