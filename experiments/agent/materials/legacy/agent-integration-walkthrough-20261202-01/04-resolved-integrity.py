import gzip,hashlib,json,os,pathlib,subprocess
raw=pathlib.Path("/var/lib/pacman/local/omarchy-4.5.0-3/mtree").read_bytes()
text=gzip.decompress(raw).decode() if raw[:2]==b"\x1f\x8b" else raw.decode()
for path in [pathlib.Path("/usr/share/omarchy/bin/omarchy-agent"),pathlib.Path("/usr/share/omarchy/bin/omarchy-default-agent"),pathlib.Path("/usr/share/omarchy/bin/omarchy-launch-tui")]:
    link_records=[x for x in text.splitlines() if x.startswith("."+str(path)+" ")]
    target=path.resolve(strict=True)
    file_records=[x for x in text.splitlines() if x.startswith("."+str(target)+" ")]
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    print(json.dumps({"path":str(path),"is_symlink":path.is_symlink(),"link_target":os.readlink(path) if path.is_symlink() else None,"link_matches_manifest":bool(link_records) and ("link="+os.readlink(path)) in link_records[0] if path.is_symlink() else None,"resolved_target":str(target),"sha256":digest,"target_manifest":file_records,"file_matches_manifest":bool(file_records) and ("sha256digest="+digest) in file_records[0]}))
folder=pathlib.Path("/home/test-user/.local/share/mise/installs/opencode/2.4.3")
if folder.is_dir():
    print("OPENCODE_PACKAGE_ROOT",[(p.name,p.is_dir(),p.is_symlink()) for p in folder.iterdir()][:20])
    for path in [folder/"opencode",folder/"bin/opencode"]:
        if path.is_file():
            with path.open("rb") as f: header=f.read(4)
            print("OPENCODE_EXECUTABLE",str(path),"resolved",str(path.resolve()),"size",path.stat().st_size,"header_hex",header.hex())
print("LIBC",subprocess.run(["getconf","GNU_LIBC_VERSION"],capture_output=True,text=True).stdout.strip())
