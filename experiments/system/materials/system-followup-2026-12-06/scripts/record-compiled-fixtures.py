"""Capture executable output, hashes, inputs and compiler diagnostics."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'evidence/compiled-fixtures-01'
OUT.mkdir(exist_ok=False)
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe'
source=TASK/'scripts/mm-request-extended.c'
exe=OUT/'mm-request-extended.exe'
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
cmd=[str(zig),'cc','-target','x86_64-windows-gnu','-O1','-Wall','-Wextra','-o',str(exe),str(source)]
build=subprocess.run(cmd,capture_output=True,text=True,env=env)
(OUT/'build.json').write_text(json.dumps(dict(command=cmd,exit_code=build.returncode,stdout=build.stdout,stderr=build.stderr),indent=2),encoding='utf-8')
assert build.returncode==0,build.stderr
negative=subprocess.run([str(exe),'--selftest-fail'],capture_output=True,text=True)
assert negative.returncode==73,negative
mm=subprocess.run([str(exe)],capture_output=True,text=True)
oomd_exe=TASK/'evidence/oomd-build-01/oomd-decision-fixture.exe'
oomd=subprocess.run([str(oomd_exe)],capture_output=True,text=True)
for name,result in [('negative-selftest',negative),('mm',mm),('oomd',oomd)]:
    (OUT/f'{name}-stdout.jsonl').write_text(result.stdout,encoding='utf-8')
    (OUT/f'{name}-stderr.txt').write_text(result.stderr,encoding='utf-8')
assert mm.returncode==oomd.returncode==0,(mm.stderr,oomd.stderr)
header=TASK/'sources/toolchain-and-systemd-downloads/gfp_types.h'
enum=header.read_text(encoding='utf-8').split('enum {',1)[1].split('#ifdef',1)[0]
bits={name:i for i,name in enumerate(re.findall(r'___GFP_(\w+)_BIT',enum))}
assert bits['RETRY_MAYFAIL']==14 and bits['NOFAIL']==15 and bits['NORETRY']==16
assert [bits[n] for n in ('HIGHMEM','MOVABLE','IO','FS','NOWARN','COMP','NOMEMALLOC','HARDWALL')]==[1,3,6,7,13,18,19,20]
paths=[source,TASK/'scripts/mm-request-fixture.c',TASK/'scripts/oomd-decision-fixture.c',header,exe,oomd_exe]
for p in paths[:3]:(OUT/p.name).write_bytes(p.read_bytes())
mm_rows=[json.loads(x) for x in mm.stdout.splitlines()]
oomd_rows=[json.loads(x) for x in oomd.stdout.splitlines()]
record=dict(files={str(p.relative_to(TASK)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
            compiler='Zig 0.13.0 x86_64-windows-gnu -O1',selftest_exit=negative.returncode,
            mm_exit=mm.returncode,oomd_exit=oomd.returncode,flag_bit_positions=bits,
            mm_summaries=[r for r in mm_rows if r['case']!='classification-grid'],oomd_cases=oomd_rows)
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert json.loads((OUT/'results.json').read_text(encoding='utf-8'))==record
print(json.dumps(record,indent=2))
