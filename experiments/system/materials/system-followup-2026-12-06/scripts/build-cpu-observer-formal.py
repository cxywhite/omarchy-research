"""Create a separately named single-condition runner from the validated pilot."""
import ast
import hashlib
import json
from pathlib import Path

TASK=Path(__file__).resolve().parents[1]
source=TASK/'scripts/overnight-cpu-observer.py';text=source.read_text(encoding='utf-8')
old='matrix=[(100,0),(20,10)]'
assert text.count(old)==1
new="matrix=[(int(os.environ['TEST_WEIGHT']),int(os.environ['TEST_NICE']))]\nassert matrix[0] in ((100,0),(20,0),(100,10),(20,10))"
text=text.replace(old,new)
text=text.replace('rows=[]\nfor weight,nice in matrix:',"available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))\nassert available>3*1024*1024\nrows=[]\nfor weight,nice in matrix:")
ast.parse(text)
out=TASK/'scripts/overnight-cpu-observer-formal.py'
with out.open('x',encoding='utf-8') as f:f.write(text)
manifest=dict(source_hash=hashlib.sha256(source.read_bytes()).hexdigest(),output_hash=hashlib.sha256(out.read_bytes()).hexdigest(),changes='Single validated environment condition plus guest resource gate; measurement logic unchanged.')
with (TASK/'analysis/overnight-cpu-formal-build.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
print(json.dumps(manifest))
