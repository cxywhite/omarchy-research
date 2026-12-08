"""Read-only verification of published experiment files; no model requests."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1]
manifest=ROOT/'repository-validation/file-inventory/agent-study-files.json'
rows=json.loads(manifest.read_text(encoding='utf-8'))
failures=[];parsed=0
for row in rows:
 p=(ROOT/row['published_path']).resolve()
 if not p.is_relative_to(ROOT) or not p.is_file():failures.append({'file':row['published_path'],'reason':'missing or outside root'});continue
 if hashlib.sha256(p.read_bytes()).hexdigest()!=row['published_sha256']:failures.append({'file':row['published_path'],'reason':'checksum'})
 if p.suffix=='.json':
  try:json.loads(p.read_text(encoding='utf-8-sig'));parsed+=1
  except ValueError:failures.append({'file':row['published_path'],'reason':'JSON syntax'})
print(json.dumps({'files':len(rows),'json_files_parsed':parsed,'failures':failures},ensure_ascii=False))
raise SystemExit(bool(failures))
