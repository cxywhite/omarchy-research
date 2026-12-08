from pathlib import Path
import hashlib,json,re,time,urllib.request
ROOT=Path(__file__).resolve().parent
URL="https://github.com/aaif-goose/goose/releases/download/v1.59.0/goose-x86_64-unknown-linux-gnu.tar.gz"
CHECKSUM_SOURCE="https://github.com/aaif-goose/goose/releases/expanded_assets/v1.59.0"
target=ROOT/"goose-linux.tar.gz"
audit=ROOT/"goose-download.json"
if target.exists() or audit.exists():
    raise RuntimeError("Download target exists; preserve it")
headers={"User-Agent":"Omarchy-integration-research"}
with urllib.request.urlopen(urllib.request.Request(CHECKSUM_SOURCE,headers=headers),timeout=30) as response:
    listing=response.read(2*1024*1024).decode()
rows=[row for row in re.findall(r"<li\b[^>]*>.*?</li>",listing,re.S) if ('href="/aaif-goose/goose/releases/download/v1.59.0/goose-x86_64-unknown-linux-gnu.tar.gz"') in row]
if len(rows)!=1:raise RuntimeError("Expected one official asset row")
match=re.search(r"sha256:([0-9a-fA-F]{64})",rows[0])
if not match:raise RuntimeError("Official checksum missing")
expected=match.group(1).lower()
started=time.monotonic()
digest=hashlib.sha256()
size=0
with urllib.request.urlopen(urllib.request.Request(URL,headers=headers),timeout=60) as response,target.open("xb") as out:
    while True:
        chunk=response.read(1024*1024)
        if not chunk:break
        size+=len(chunk)
        if size>300*1024*1024:raise RuntimeError("Size limit exceeded")
        digest.update(chunk)
        out.write(chunk)
actual=digest.hexdigest()
if actual!=expected:raise RuntimeError("Official checksum mismatch; retained file requires inspection")
verified=hashlib.sha256(target.read_bytes()).hexdigest()==expected
record={"url":URL,"checksum_source":CHECKSUM_SOURCE,"sha256":actual,"verified":verified,"bytes":size,"elapsed_seconds":round(time.monotonic()-started,3)}
with audit.open("x",encoding="utf-8") as out:json.dump(record,out,indent=2)
assert json.loads(audit.read_text(encoding="utf-8"))==record
print(json.dumps(record),flush=True)
