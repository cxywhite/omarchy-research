"""Run original hierarchy weight helper with explicit Linux 64-bit arithmetic."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'deliverables/2026-12-04/system-comparison/sources/derived-kernel/kernel/sched/fair.c'
BASE=TASK/'evidence/overnight-reweight-state-01/fixture.c'
OUT=TASK/'evidence/overnight-hierarchy-weight-02';OUT.mkdir(exist_ok=False)
text=SOURCE.read_text(encoding='utf-8')
def func(signature):
    pos=text.index(signature);left=text.index('{',pos);depth=1
    for i in range(left+1,len(text)):
        depth+=(text[i]=='{')-(text[i]=='}')
        if depth==0:return text[pos:i+1]
    raise ValueError(signature)
calc=func('unsigned long __calc_prop_weight(')
current=func('static void reweight_curr_eevdf(')
header=BASE.read_text(encoding='utf-8').split('int main(void)',1)[0]
old='struct sched_entity{struct load_weight h_load;s64 vlag;u64 deadline,vruntime,vprot;bool rel_deadline;};'
new='struct cfs_rq;\nstruct sched_entity{struct load_weight h_load;s64 vlag;u64 deadline,vruntime,vprot;bool rel_deadline;struct load_weight load;struct sched_entity *parent;struct cfs_rq *owner;bool on_rq,sched_delayed;};'
assert old in header;header=header.replace(old,new)
old='struct cfs_rq{struct sched_entity *curr;u64 avruntime;unsigned h_nr_queued;};'
new='struct cfs_rq{struct sched_entity *curr;u64 avruntime;unsigned h_nr_queued;struct load_weight load;bool h_curr;};'
assert old in header;header=header.replace(old,new)
extra=r'''
#define NICE_0_LOAD (1ULL<<20)
#define MIN_SHARES 2
#define max(a,b) ((a)>(b)?(a):(b))
#define parent_entity(se) ((se)->parent)
#define cfs_rq_of(se) ((se)->owner)
#define for_each_sched_entity(se) for(;(se);(se)=(se)->parent)
#define reweight_eevdf after_reweight
'''
main=r'''
int main(void){
 const char *names[]={"no-current","not-enqueued","delayed","root-only","group-half","group-quarter","minimum-floor"};
 for(int i=0;i<7;i++){
  struct cfs_rq root={.avruntime=1000,.h_nr_queued=2,.load={NICE_0_LOAD}},child={.load={2*NICE_0_LOAD},.h_curr=true};
  struct sched_entity group={.load={NICE_0_LOAD/2},.owner=&root};
  struct sched_entity se={.h_load={NICE_0_LOAD},.vlag=100,.deadline=1100,.vruntime=900,.vprot=900,
                         .load={NICE_0_LOAD},.parent=i>=4?&group:NULL,.owner=i>=4?&child:&root,.on_rq=true};
  root.curr=i==0?NULL:&se;if(i==1)se.on_rq=false;if(i==2)se.sched_delayed=true;
  if(i==5)child.load.weight=4*NICE_0_LOAD;
  if(i==6){se.load.weight=1;child.load.weight=4*NICE_0_LOAD;se.vruntime=1000;se.vprot=1000;se.vlag=0;}
  dequeues=enqueues=0;
  reweight_curr_eevdf(&root);
  uint64_t expected=i==4?NICE_0_LOAD/4:i==5?NICE_0_LOAD/8:i==6?2:NICE_0_LOAD;
  CHECK(se.h_load.weight==expected && root.h_nr_queued==2 && dequeues==0 && enqueues==0);
  printf("{\"case\":\"%s\",\"effective_weight\":%llu,\"expected\":%llu,\"queued\":%u,\"vruntime\":%llu,\"vprot\":%llu}\n",names[i],(unsigned long long)se.h_load.weight,(unsigned long long)expected,root.h_nr_queued,(unsigned long long)se.vruntime,(unsigned long long)se.vprot);
 }
 for(int mask=0;mask<8;mask++){
  struct cfs_rq owner={.h_curr=!!(mask&2)};struct sched_entity parent={0},current={0};
  struct sched_entity se={.parent=(mask&1)?&parent:NULL,.owner=&owner};
  struct {struct cfs_rq cfs;}rq_store={.cfs={.curr=(mask&4)?&current:&se}};
  struct sched_entity *task=&se;
  bool actual=parent_entity(task)&&cfs_rq_of(task)->h_curr&&task!=rq_store.cfs.curr;
  CHECK(actual==(mask==7));
  printf("{\"case\":\"weight-change-gate-%d\",\"has_parent\":%d,\"shared_active_group\":%d,\"different_current\":%d,\"reweight_current\":%d}\n",mask,!!(mask&1),!!(mask&2),!!(mask&4),actual);
 }
 return 0;
}
'''
code=header+extra+calc+'\n'+current+'\n'+main
code=re.sub(r'\bunsigned long\b(?! long)','uint64_t',code).replace('long old_weight','int64_t old_weight')
(OUT/'original-helpers.c').write_text(calc+'\n'+current,encoding='utf-8')
(OUT/'fixture.c').write_text(code,encoding='utf-8')
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe';exe=OUT/'fixture.exe'
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
cmd=[str(zig),'cc','-target','x86_64-windows-gnu','-O1','-o',str(exe),str(OUT/'fixture.c')]
b=subprocess.run(cmd,capture_output=True,text=True,env=env)
(OUT/'build.json').write_text(json.dumps(dict(command=cmd,exit_code=b.returncode,stdout=b.stdout,stderr=b.stderr),indent=2),encoding='utf-8')
assert b.returncode==0,b.stderr
r=subprocess.run([str(exe)],capture_output=True,text=True)
record=dict(sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (SOURCE,BASE)},
            adaptation='Original helper bodies and prior 0151 functions; unsigned long mapped to uint64_t for Linux64 ABI; mock task hierarchy, in-range lag and queue counts. 0153 gate alone replayed.',
            exit_code=r.returncode,stderr=r.stderr,cases=[json.loads(line) for line in r.stdout.splitlines()])
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert r.returncode==0 and len(record['cases'])==15,r.stderr
print(json.dumps(record,indent=2))
