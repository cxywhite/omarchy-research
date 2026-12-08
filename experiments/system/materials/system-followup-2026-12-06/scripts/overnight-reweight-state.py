"""Compile original 0151 functions and a precisely reversed pre-patch variant."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'deliverables/2026-12-04/system-comparison/sources/derived-kernel/kernel/sched/fair.c'
PATCH=ROOT/'deliverables/2026-12-04/system-comparison/sources/omarchy-packages/pkgbuilds/linux-omarchy/0151-sched-eevdf-fix-vprot-across-reweighting.patch'
OUT=TASK/'evidence/overnight-reweight-state-01';OUT.mkdir(exist_ok=False)
text=SOURCE.read_text(encoding='utf-8')
def func(signature):
    pos=text.index(signature);left=text.index('{',pos);depth=1
    for i in range(left+1,len(text)):
        depth+=(text[i]=='{')-(text[i]=='}')
        if depth==0:return text[pos:i+1]
    raise ValueError(signature)
rescale=func('static void\nrescale_entity(')
after=func('static void reweight_eevdf(')
protect=func('static inline bool protect_slice(')
cancel=func('static inline void cancel_protect_slice(')
added='\t\tif (rel_vprot)\n\t\t\tse->vprot += avruntime;\n\t\telse if (curr)\n\t\t\tse->vprot = se->vruntime;'
assert after.count(added)==1 and '+\t\telse if (curr)' in PATCH.read_text(encoding='utf-8')
before=after.replace(added,'')
needle='\tif (on_rq) {\n\t\tse->deadline += avruntime;'
assert before.count(needle)==1
before=before.replace(needle,'\tif (on_rq) {\n\t\tif (rel_vprot)\n\t\t\tse->vprot += avruntime;\n\t\tse->deadline += avruntime;').replace('static void reweight_eevdf(','static void before_reweight(')
after=after.replace('static void reweight_eevdf(','static void after_reweight(')
header=r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
typedef uint64_t u64;typedef int64_t s64;
struct load_weight{unsigned long weight;};
struct sched_entity{struct load_weight h_load;s64 vlag;u64 deadline,vruntime,vprot;bool rel_deadline;};
struct cfs_rq{struct sched_entity *curr;u64 avruntime;unsigned h_nr_queued;};
#define CHECK(x) do{if(!(x)){fprintf(stderr,"check %s line %d\n",#x,__LINE__);exit(73);}}while(0)
#define div64_long(n,d) ((s64)(n)/(s64)(d))
#define avg_vruntime(rq) ((rq)->avruntime)
#define entity_lag(rq,se,v) ((s64)((v)-(se)->vruntime))
#define update_load_set(load,value) ((load)->weight=(value))
#define vruntime_cmp(a,op,b) ((s64)((a)-(b))<0)
static int dequeues,enqueues;
#define __dequeue_entity(rq,se) (dequeues++)
#define __enqueue_entity(rq,se) (enqueues++)
'''
main=r'''
int main(void){
 const char *names[]={"current-unprotected-down","current-protected-down","current-unprotected-up","current-same-weight","noncurrent-unprotected-down","offqueue-down","current-old-protection-expired"};
 for(int i=0;i<7;i++)for(int variant=0;variant<2;variant++){
  struct sched_entity se={.h_load={1024},.vlag=100,.deadline=1100,.vruntime=900,.vprot=i==1?950:i==6?850:900,.rel_deadline=false};
  bool current=i!=4,on_rq=i!=5;unsigned long weight=i==2?2048:i==3?1024:512;
  struct cfs_rq rq={.curr=current?&se:NULL,.avruntime=1000,.h_nr_queued=2};dequeues=enqueues=0;
  (variant?after_reweight:before_reweight)(&rq,&se,weight,on_rq);
  u64 expected_runtime=i==2?950:(i==3||i==5)?900:800;
  u64 expected_protection=i==1?900:i==6?(variant?800:850):900;
  if(variant && current && on_rq && i!=1 && i!=3)expected_protection=expected_runtime;
  CHECK(se.vruntime==expected_runtime && se.vprot==expected_protection && rq.h_nr_queued==2);
  CHECK(dequeues==(i==4) && enqueues==(i==4));
  printf("{\"case\":\"%s\",\"version\":\"%s\",\"weight\":%lu,\"vruntime\":%llu,\"vprot\":%llu,\"protected\":%d,\"deadline\":%llu,\"vlag\":%lld,\"dequeues\":%d,\"enqueues\":%d}\n",names[i],variant?"after-0151":"before-0151",se.h_load.weight,(unsigned long long)se.vruntime,(unsigned long long)se.vprot,protect_slice(&se),(unsigned long long)se.deadline,(long long)se.vlag,dequeues,enqueues);
 }
 for(int i=0;i<3;i++){
  struct sched_entity se={.vruntime=900,.vprot=i==2?900:1100};bool donor=i!=1;
  if(donor)cancel_protect_slice(&se);
  CHECK(se.vprot==(i==1?1100:900));
  printf("{\"case\":\"donor-cancel-%d\",\"donor\":%d,\"vprot\":%llu,\"protected\":%d}\n",i,donor,(unsigned long long)se.vprot,protect_slice(&se));
 }
 return 0;
}
'''
(OUT/'original-functions.c').write_text(rescale+'\n'+func('static void reweight_eevdf(')+'\n'+protect+'\n'+cancel,encoding='utf-8')
(OUT/'fixture.c').write_text(header+protect+'\n'+cancel+'\n'+rescale+'\n'+before+'\n'+after+'\n'+main,encoding='utf-8')
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe';exe=OUT/'fixture.exe'
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
cmd=[str(zig),'cc','-target','x86_64-windows-gnu','-O1','-o',str(exe),str(OUT/'fixture.c')]
b=subprocess.run(cmd,capture_output=True,text=True,env=env)
(OUT/'build.json').write_text(json.dumps(dict(command=cmd,exit_code=b.returncode,stdout=b.stdout,stderr=b.stderr),indent=2),encoding='utf-8')
assert b.returncode==0,b.stderr
r=subprocess.run([str(exe)],capture_output=True,text=True)
record=dict(sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (SOURCE,PATCH)},
            adaptation='Original arithmetic/state functions; fixed average virtual time and unclamped in-range lag; queue ops counted; patch 0151 reversed for before variant. Donor caller condition supplied.',
            exit_code=r.returncode,stderr=r.stderr,cases=[json.loads(line) for line in r.stdout.splitlines()])
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert r.returncode==0 and len(record['cases'])==17,r.stderr
print(json.dumps(record,indent=2))
