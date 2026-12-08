from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parent
path=Path(sys.argv[1]).resolve()
assert path.parent==ROOT and path.suffix=='.py'
assert not (ROOT/(path.stem+'.json')).exists()
code=path.read_text(encoding='utf-8')
compile(code,path.name,'exec')
queue=ROOT/'jobs.jsonl'
before=queue.read_bytes()
jobs=[json.loads(x) for x in before.decode().splitlines()]
assert not any(j.get('id')==path.stem or j.get('action')=='stop' for j in jobs)
addition=(json.dumps({'id':path.stem,'code':code})+'\n').encode()
with queue.open('ab') as f:f.write(addition)
assert queue.read_bytes()==before+addition
print('QUEUED '+path.stem)
