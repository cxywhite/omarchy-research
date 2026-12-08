"""Compile original Xe control flow before/after 8226 and exact added helpers."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
BASE=ROOT/'deliverables/2026-12-04/system-comparison/sources/linux-7.3.6-extra/drivers/gpu/drm/xe/xe_shrinker.c'
PATCHES=ROOT/'deliverables/2026-12-04/system-comparison/sources/omarchy-packages/pkgbuilds/linux-omarchy'
OUT=TASK/'evidence/overnight-xe-control-02';OUT.mkdir(exist_ok=False)
def func(text,start):
    pos=text.index(start);left=text.index('{',pos);depth=1
    for i in range(left+1,len(text)):
        depth+=(text[i]=='{')-(text[i]=='}')
        if depth==0:return text[pos:i+1]
    raise ValueError(start)
def added(name):
    return '\n'.join(x[1:] for x in (PATCHES/name).read_text(encoding='utf-8').splitlines() if x.startswith('+') and not x.startswith('+++'))
walk=func(BASE.read_text(encoding='utf-8'),'static int xe_shrinker_walk(')
patch8226=added('8226-xe-shrinker-skip-repeat-walks-when-all-kept.patch')
assert 'if (ret || *scanned >= to_scan || all_kept)' in patch8226
assert walk.count('freed);')==3
before=walk.replace('static int xe_shrinker_walk(', 'static int before_walk(').replace('__xe_shrinker_walk(', 'walk_before_call(')
after=walk.replace('static int xe_shrinker_walk(', 'static int after_walk(').replace('__xe_shrinker_walk(', 'walk_after_call(')
after=after.replace('\tint ret;', '\tbool all_kept;\n\tint ret;',1).replace('freed);','freed, &all_kept);')
after=after.replace('if (ret || *scanned >= to_scan)','if (ret || *scanned >= to_scan || all_kept)',1)
failed=func(added('8218-xe-shrinker-protect-active-vms-until-kswapd-fails.patch'),'static bool xe_shrinker_kswapd_failed(')
bulk=func(added('8228-xe-shrinker-skip-protected-vm-lru-range.patch'),'void xe_bo_update_bulk_unkept(')
header=r'''
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"check %s line %d\n",#x,__LINE__);exit(73);}}while(0)
struct xe_shrinker{int unused;};
struct ttm_operation_ctx{bool no_wait_gpu;};
struct xe_bo_shrink_flags{bool purge,writeback,keep_active;};
#define swap(a,b) do{bool tmp=(a);(a)=(b);(b)=tmp;}while(0)
static int calls,case_id;static bool kept;static unsigned long count_first,count_second;static int first_error;
static bool trace_wait[3],trace_write[3];
static int walk_after_call(struct xe_shrinker*s,struct ttm_operation_ctx*c,struct xe_bo_shrink_flags flags,unsigned long budget,unsigned long*scanned,unsigned long*freed,bool*all_kept){
 (void)s;(void)budget;(void)freed;CHECK(calls<3);trace_wait[calls]=c->no_wait_gpu;trace_write[calls]=flags.writeback;
 *all_kept=kept;*scanned+=(calls==0?count_first:calls==1?count_second:0);
 calls++;return calls==1?first_error:0;
}
static int walk_before_call(struct xe_shrinker*s,struct ttm_operation_ctx*c,struct xe_bo_shrink_flags f,unsigned long b,unsigned long*scanned,unsigned long*freed){bool k;return walk_after_call(s,c,f,b,scanned,freed,&k);}
static bool online;static struct{int kswapd_failures;}node;
#define node_online(nid) online
#define NODE_DATA(nid) (&node)
#define atomic_read(ptr) (*(ptr))
struct xe_vm{unsigned int bulk_unkept;};
struct xe_bo{struct xe_vm *vm;struct{bool bulk_move;}ttm;bool vm_mapped,bulk_unkept;struct{int state;}purgeable;};
#define XE_MADV_PURGEABLE_DONTNEED 1
#define xe_bo_assert_held(bo) ((void)(bo))
'''
main=r'''
int main(void){
 for(int c=0;c<7;c++){
  kept=(c==0 || c==1);count_first=c==3?10:0;count_second=c==6?10:0;first_error=c==4?-5:0;
  bool initial_nowait=c==1 || c==5;bool writeback=c!=1 && c!=5;
  for(int variant=0;variant<2;variant++){
   calls=0;memset(trace_wait,0,sizeof(trace_wait));memset(trace_write,0,sizeof(trace_write));
   struct ttm_operation_ctx ctx={initial_nowait};struct xe_shrinker s={0};
   struct xe_bo_shrink_flags f={true,writeback,true};unsigned long scanned=0,freed=0;
   int ret=(variant?after_walk:before_walk)(&s,&ctx,f,10,&scanned,&freed);
   int expected=(c==0?(variant?1:3):c==2?3:c==6?2:1);
   CHECK(calls==expected && ret==first_error && ctx.no_wait_gpu==initial_nowait);
   printf("{\"case\":\"XW%d\",\"version\":\"%s\",\"all_kept\":%d,\"calls\":%d,\"scanned\":%lu,\"return\":%d,\"wait_flags\":[%d,%d,%d],\"write_flags\":[%d,%d,%d]}\n",c,variant?"after-8226":"before-8226",kept,calls,scanned,ret,trace_wait[0],trace_wait[1],trace_wait[2],trace_write[0],trace_write[1],trace_write[2]);
  }
 }
 for(int i=0;i<4;i++){
  online=!!(i&1);node.kswapd_failures=!!(i&2);bool keep_active=!xe_shrinker_kswapd_failed(0);
  CHECK(keep_active==!(online && node.kswapd_failures));
  printf("{\"case\":\"XF%d\",\"online\":%d,\"failures\":%d,\"keep_active\":%d}\n",i,online,node.kswapd_failures,keep_active);
 }
 struct xe_vm vm={0};struct xe_bo bo={.vm=&vm,.ttm={true},.vm_mapped=true};
 for(int step=0;step<7;step++){
  if(step==1)bo.vm_mapped=false;
  if(step==3)bo.vm_mapped=true;
  if(step==4)bo.purgeable.state=1;
  if(step==5)bo.ttm.bulk_move=false;
  if(step==6)bo.vm=NULL;
  xe_bo_update_bulk_unkept(&bo);
  unsigned expected=(step==1||step==2||step==4)?1:0;CHECK(vm.bulk_unkept==expected);
  printf("{\"case\":\"XB%d\",\"bulk_unkept_count\":%u,\"object_unkept\":%d}\n",step,vm.bulk_unkept,bo.bulk_unkept);
 }
 return 0;
}
'''
(OUT/'control-fixture.c').write_text(header+before+'\n'+after+'\n'+failed+'\n'+bulk+'\n'+main,encoding='utf-8')
(OUT/'extracted-before.c').write_text(walk,encoding='utf-8')
(OUT/'adapted-after.c').write_text(after,encoding='utf-8')
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe';exe=OUT/'control-fixture.exe'
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
cmd=[str(zig),'cc','-target','x86_64-windows-gnu','-O1','-o',str(exe),str(OUT/'control-fixture.c')]
b=subprocess.run(cmd,capture_output=True,text=True,env=env)
(OUT/'build.json').write_text(json.dumps(dict(command=cmd,exit_code=b.returncode,stdout=b.stdout,stderr=b.stderr),indent=2),encoding='utf-8')
assert b.returncode==0,b.stderr
r=subprocess.run([str(exe)],capture_output=True,text=True)
paths=[BASE,*[PATCHES/n for n in ('8218-xe-shrinker-protect-active-vms-until-kswapd-fails.patch','8226-xe-shrinker-skip-repeat-walks-when-all-kept.patch','8228-xe-shrinker-skip-protected-vm-lru-range.patch')]]
result=dict(sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
            adaptation='Original outer control function plus explicit 8226 changes; scan backend records synthetic statuses. Original 8218/8228 helper bodies. No GPU execution.',
            exit_code=r.returncode,stderr=r.stderr,cases=[json.loads(line) for line in r.stdout.splitlines()])
(OUT/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
assert r.returncode==0 and len(result['cases'])==25,r.stderr
print(json.dumps(result,indent=2))
