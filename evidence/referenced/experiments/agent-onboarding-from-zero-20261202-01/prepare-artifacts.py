from pathlib import Path
import urllib.request, json, hashlib, base64, tarfile, io, concurrent.futures, sys

ROOT = Path(__file__).resolve().parent

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Omarchy-isolated-agent-study"})
    with urllib.request.urlopen(req, timeout=120) as response:
        return response.read(300 * 1024 * 1024 + 1)

def save(path, data):
    if path.exists():
        assert path.read_bytes() == data, str(path)
        return
    with path.open("xb") as f:
        f.write(data)
    assert path.read_bytes() == data

def core():
    url = "https://registry.npmjs.org/@cline%2fcli-linux-x64/3.0.76"
    raw = fetch(url)
    save(ROOT / "references/cline-platform.json", raw)
    obj = json.loads(raw)
    data = fetch(obj["dist"]["tarball"])
    algorithm, expected = obj["dist"]["integrity"].split("-", 1)
    assert algorithm == "sha512"
    assert base64.b64encode(hashlib.sha512(data).digest()).decode() == expected
    save(ROOT / "artifacts/cline-linux.tgz", data)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        members = [{"name": m.name, "bytes": m.size, "mode": oct(m.mode)} for m in archive.getmembers()]
    print("CLINE", json.dumps({"metadata_url": url, "tarball": obj["dist"]["tarball"], "sha256": hashlib.sha256(data).hexdigest(), "members": members}), flush=True)
    url = "https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv-python/download-metadata.json"
    raw = fetch(url)
    save(ROOT / "references/python-download-metadata.json", raw)
    obj = json.loads(raw)
    matches = {k:v for k,v in obj.items() if "cpython-3.12." in k and "linux-x86_64-gnu" in k and "freethreaded" not in k}
    print("PYTHON_CANDIDATES", json.dumps(matches), flush=True)
    records = [{"name": "cline", "source": obj2} for obj2 in [{"url": obj["url"]}] ] if False else []

if __name__ == "__main__":
    core()
