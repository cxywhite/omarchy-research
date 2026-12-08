import hashlib
import json
import pathlib
import urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
BASE="https://geo.mirror.pkgbuild.com/images/v20261101.620452/"
NAME="Arch-Linux-x86_64-cloudimg-20261101.620452.qcow2"
with urllib.request.urlopen(BASE+NAME+".SHA256",timeout=30) as response:
    checksum=response.read()
expected=checksum.decode().split()[0]
with (ROOT/"assets"/(NAME+".SHA256")).open("xb") as output:
    output.write(checksum)
sha=hashlib.sha256()
size=0
with urllib.request.urlopen(BASE+NAME,timeout=60) as response, (ROOT/"assets"/NAME).open("xb") as output:
    while chunk:=response.read(1024*1024):
        output.write(chunk)
        sha.update(chunk)
        size+=len(chunk)
        if size%(128*1024*1024)==0:
            print(str(size//(1024*1024))+" MiB",flush=True)
if sha.hexdigest()!=expected:
    raise ValueError("Historical image checksum mismatch")
record={"url":BASE+NAME,"bytes":size,"sha256":sha.hexdigest(),"official_checksum_verified":True}
with (ROOT/"validation"/"historical-image-verification.json").open("x",encoding="utf-8") as output:
    json.dump(record,output,indent=2)
print(json.dumps(record),flush=True)
