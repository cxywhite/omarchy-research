"""Original pressure-duration function with two independently changing contexts."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess

TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'evidence/overnight-pressure-contexts-01';OUT.mkdir(exist_ok=False)
previous=TASK/'scripts/run-pressure-state.py'
tree=ast.parse(previous.read_text(encoding='utf-8'))
header=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='header' for t in n.targets))
replacements={
 'typedef struct {OomdCGroupContext *item;}Hashmap;':'typedef struct {OomdCGroupContext *items[2];}Hashmap;',
 'typedef struct {int count;}Set;':'typedef struct {int count;OomdCGroupContext *selected[2];}Set;',
 'for(int i=0;i<1;i++)if(((ctx)=(h)->item,(key)=NULL,1))':'for(int i=0;i<2;i++)if(((ctx)=(h)->items[i],(key)=NULL,1))',
 'static int set_put(Set*s,OomdCGroupContext*c){(void)c;s->count++;return 1;}':'static int set_put(Set*s,OomdCGroupContext*c){s->selected[s->count++]=c;return 1;}'
}
for before,after in replacements.items():
    assert before in header,before
    header=header.replace(before,after)
source=TASK/'sources/toolchain-and-systemd-downloads/oomd-util.c'
text=source.read_text(encoding='utf-8')
body=text[text.index('int oomd_pressure_above('):text.index('uint64_t oomd_pgscan_rate(')]
main=r'''
int main(void){
 int t[]={100,104,108,109,110,114,119,120,121,122,130,131,132,142};
 int a[]={61,61,60,61,61,61,61,61,59,61,61,61,61,60};
 int b[]={59,61,61,61,61,61,61,61,61,60,61,61,61,61};
 int expected_a[]={0,0,0,0,0,0,1,1,0,0,0,0,1,0};
 int expected_b[]={0,0,0,0,0,1,1,1,1,0,0,0,0,1};
 OomdCGroupContext ca={.mem_pressure_limit=60,.mem_pressure_duration_usec=10000000ULL};
 OomdCGroupContext cb={.mem_pressure_limit=60,.mem_pressure_duration_usec=10000000ULL};
 Hashmap h={{&ca,&cb}};
 for(int i=0;i<14;i++){
  clock_usec=t[i]*1000000ULL;ca.memory_pressure.avg10=a[i];cb.memory_pressure.avg10=b[i];
  Set *selected=NULL;int ret=oomd_pressure_above(&h,&selected);bool got_a=false,got_b=false;
  if(selected)for(int j=0;j<selected->count;j++){got_a|=selected->selected[j]==&ca;got_b|=selected->selected[j]==&cb;}
  assert(got_a==expected_a[i] && got_b==expected_b[i]);assert(ret==(got_a||got_b));
  printf("{\"time\":%d,\"pressure_a\":%d,\"pressure_b\":%d,\"start_a\":%llu,\"start_b\":%llu,\"selected_a\":%d,\"selected_b\":%d}\n",t[i],a[i],b[i],(unsigned long long)(ca.mem_pressure_limit_hit_start/1000000),(unsigned long long)(cb.mem_pressure_limit_hit_start/1000000),got_a,got_b);
 }
 return 0;
}
'''
(OUT/'original-pressure-contexts.c').write_text(header+body+main,encoding='utf-8')
(OUT/'extracted-original.c').write_text(body,encoding='utf-8')
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe'
exe=OUT/'pressure-contexts.exe'
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
cmd=[str(zig),'cc','-target','x86_64-windows-gnu','-O1','-o',str(exe),str(OUT/'original-pressure-contexts.c')]
build=subprocess.run(cmd,capture_output=True,text=True,env=env)
(OUT/'build.json').write_text(json.dumps(dict(command=cmd,exit_code=build.returncode,stdout=build.stdout,stderr=build.stderr),indent=2),encoding='utf-8')
assert build.returncode==0,build.stderr
r=subprocess.run([str(exe)],capture_output=True,text=True)
record=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
            adaptation='Original oomd_pressure_above unchanged; two contexts, in-memory Set and supplied clock. No memory pressure or kill invoked.',
            exit_code=r.returncode,stderr=r.stderr,cases=[json.loads(line) for line in r.stdout.splitlines()])
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert r.returncode==0 and len(record['cases'])==14,r.stderr
print(json.dumps(record,indent=2))
