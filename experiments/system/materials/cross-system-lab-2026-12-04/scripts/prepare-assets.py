"""Fetch fixed public assets into a new lab without replacing any file."""
import hashlib
import json
import pathlib
import struct
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
for name in ("assets", "configs", "evidence", "analysis", "validation", "access", "machines", "sources", "tools"):
    (ROOT / name).mkdir(exist_ok=True)

BASE = "https://geo.mirror.pkgbuild.com/images/latest/"
IMAGE = "Arch-Linux-x86_64-cloudimg-20261201.633489.qcow2"

def fetch(url, target):
    if target.exists():
        raise FileExistsError(f"Preserving existing asset: {target.name}")
    request = urllib.request.Request(url, headers={"User-Agent": "Omarchy-comparison-lab/1.0"})
    digest = hashlib.sha256()
    size = 0
    print("Downloading " + target.name, flush=True)
    with urllib.request.urlopen(request, timeout=60) as response, target.open("xb") as output:
        while chunk := response.read(1024 * 1024):
            output.write(chunk)
            digest.update(chunk)
            size += len(chunk)
            if size % (64 * 1024 * 1024) == 0:
                print(f"  {size // (1024 * 1024)} MiB", flush=True)
    return {"url": url, "file": target.name, "bytes": size, "sha256": digest.hexdigest()}

checksum = fetch(BASE + IMAGE + ".SHA256", ROOT / "assets" / (IMAGE + ".SHA256"))
expected = (ROOT / "assets" / (IMAGE + ".SHA256")).read_text().split()[0].lower()
image = fetch(BASE + IMAGE, ROOT / "assets" / IMAGE)
if image["sha256"] != expected:
    raise ValueError("Official image SHA256 mismatch; preserved but not usable")
with (ROOT / "assets" / IMAGE).open("rb") as source:
    header = source.read(104)
magic, version, backing_offset, backing_size, cluster_bits, virtual_size = struct.unpack(">4sIQIIQ", header[:32])
image["qcow"] = {"magic": magic.hex(), "version": version, "virtual_bytes": virtual_size, "cluster_bits": cluster_bits, "has_backing_file": bool(backing_offset or backing_size)}
image["official_checksum_verified"] = True
image["signature_verified"] = False
with (ROOT / "validation" / "image-verification.json").open("x", encoding="utf-8") as output:
    json.dump({"checked_at_utc": datetime.now(timezone.utc).isoformat(), "checksum": checksum, "image": image}, output, indent=2)
print(json.dumps(image, indent=2), flush=True)
