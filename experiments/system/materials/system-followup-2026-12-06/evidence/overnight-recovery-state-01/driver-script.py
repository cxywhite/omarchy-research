"""Compile the exact zone recovery block with before/after 8220 condition."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
BASE=ROOT/'deliverables/2026-12-04/system-comparison/sources/linux-7.3.6-extra/mm/page_alloc.c'
PATCH=ROOT/'deliverables/2026-12-04/system-comparison/sources/omarchy-packages/pkgbuilds/linux-omarchy/8220-mm-page_alloc-clear-kswapd-failures-when-a-zone-recovers.patch'
OUT=TASK/'evidence/overnight-recovery-state-01';OUT.mkdir(exist_ok=False)
text=BASE.read_text(encoding='utf-8');start=text.index('\tif (test_bit(ZONE_BELOW_HIGH, &zone->flags)',text.index('static bool free_frozen_page_commit('))
left=text.index('{',start);depth=1;end=None
for i in range(left+1,len(text)):
    depth+=(text[i]=='{')-(text[i]=='}')
    if depth==0:end=i+1;break
assert end is not None
before=text[start:end]
old='if (kswapd_test_hopeless(pgdat) &&\n\t\t    num_node_state(N_MEMORY) > 1)'
new='if (static_branch_unlikely(&kswapd_reset_on_recovery) ?\n\t\t    atomic_read(&pgdat->kswapd_failures) :\n\t\t    (kswapd_test_hopeless(pgdat) &&\n\t\t     num_node_state(N_MEMORY) > 1))'
assert before.count(old)==1
added='\n'.join(line[1:] for line in PATCH.read_text(encoding='utf-8').splitlines() if line.startswith('+') and not line.startswith('+++'))
assert new in added
after=before.replace(old,new)
header=r'''
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
struct pglist_data {int kswapd_failures;bool hopeless;};
struct zone {unsigned long flags;bool recovered;struct pglist_data *zone_pgdat;};
static bool kswapd_reset_on_recovery;static int nodes,clears;
#define CHECK(x) do{if(!(x)){fprintf(stderr,"check %s line %d\n",#x,__LINE__);exit(73);}}while(0)
#define ZONE_BELOW_HIGH 0
#define ZONE_MOVABLE 0
#define N_MEMORY 0
#define KSWAPD_CLEAR_HOPELESS_PCP 1
#define test_bit(bit,ptr) ((*(ptr))&1)
#define clear_bit(bit,ptr) (*(ptr)=0)
#define high_wmark_pages(z) 10
#define zone_watermark_ok(z,a,b,c,d) ((z)->recovered)
#define static_branch_unlikely(ptr) (*(ptr))
#define atomic_read(ptr) (*(ptr))
#define kswapd_test_hopeless(p) ((p)->hopeless)
#define num_node_state(n) nodes
static void kswapd_clear_hopeless(struct pglist_data*p,int reason){CHECK(reason==1);clears++;p->kswapd_failures=0;}
'''
main=r'''
int main(void){
 const char *names[]={"single-node-recovered","feature-disabled","old-multi-node-hopeless","below-watermark","flag-not-set","no-failures","single-node-hopeless"};
 for(int i=0;i<7;i++)for(int variant=0;variant<2;variant++){
  struct pglist_data node={.kswapd_failures=i==5?0:1,.hopeless=i==2||i==6};
  struct zone zone={.flags=i==4?0:1,.recovered=i!=3,.zone_pgdat=&node};
  nodes=i==2?2:1;kswapd_reset_on_recovery=i!=1;clears=0;
  (variant?after_recovery:before_recovery)(&zone);
  bool expected_clear=i==2 || (variant && (i==0||i==6));
  CHECK(clears==expected_clear);
  CHECK(node.kswapd_failures==((expected_clear||i==5)?0:1));
  CHECK(zone.flags==(i==3?1:0));
  bool keep_active=!node.kswapd_failures;
  printf("{\"case\":\"%s\",\"version\":\"%s\",\"feature_enabled\":%d,\"memory_nodes\":%d,\"clear_calls\":%d,\"remaining_failures\":%d,\"below_high_flag\":%lu,\"keep_active_after\":%d}\n",names[i],variant?"after-8220":"before-8220",kswapd_reset_on_recovery,nodes,clears,node.kswapd_failures,zone.flags,keep_active);
 }
 return 0;
}
'''
code=header+'\nstatic void before_recovery(struct zone *zone){\n'+before+'\n}\nstatic void after_recovery(struct zone *zone){\n'+after+'\n}\n'+main
(OUT/'original-before-block.c').write_text(before,encoding='utf-8')
(OUT/'after-block.c').write_text(after,encoding='utf-8')
(OUT/'fixture.c').write_text(code,encoding='utf-8')
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe';exe=OUT/'fixture.exe'
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
cmd=[str(zig),'cc','-target','x86_64-windows-gnu','-O1','-o',str(exe),str(OUT/'fixture.c')]
b=subprocess.run(cmd,capture_output=True,text=True,env=env)
(OUT/'build.json').write_text(json.dumps(dict(command=cmd,exit_code=b.returncode,stdout=b.stdout,stderr=b.stderr),indent=2),encoding='utf-8')
assert b.returncode==0,b.stderr
r=subprocess.run([str(exe)],capture_output=True,text=True)
record=dict(sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (BASE,PATCH)},
            adaptation='Exact zone recovery block; watermark/hopeless/static-key/node inputs supplied; clear helper only changes synthetic failure field. keep_active_after assumes online node, from 8218 condition.',
            exit_code=r.returncode,stderr=r.stderr,cases=[json.loads(line) for line in r.stdout.splitlines()])
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert r.returncode==0 and len(record['cases'])==14,r.stderr
print(json.dumps(record,indent=2))
