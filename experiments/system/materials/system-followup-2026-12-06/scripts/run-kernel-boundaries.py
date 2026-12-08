"""Run extracted kernel functions over bounded in-memory boundary cases."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
PATCHES=ROOT/'deliverables/2026-12-04/system-comparison/sources/omarchy-packages/pkgbuilds/linux-omarchy'
SCHED=ROOT/'deliverables/2026-12-04/system-comparison/sources/derived-kernel/kernel/sched/fair.c'
OUT=TASK/'evidence/kernel-boundaries-01'
OUT.mkdir(exist_ok=False)
used=[]
def added(name):
    p=PATCHES/name
    used.append(p)
    return '\n'.join(line[1:] for line in p.read_text(encoding='utf-8').splitlines()
                     if line.startswith('+') and not line.startswith('+++'))
def function(text,start):
    pos=text.index(start)
    opening=text.index('{',pos)
    depth=1
    for end in range(opening+1,len(text)):
        depth+=(text[end]=='{')-(text[end]=='}')
        if depth==0:return text[pos:end+1]
    raise ValueError(start)

btrfs=function(added('0302-btrfs-zstd-decompress-direct-to-page.patch'),'static u32 zstd_map_dest(')
xe=function(added('8211-xe-shrinker-skip-active-vm.patch'),'static bool xe_bo_bound_to_active_vm(')
# Apply only the two later helper edits, checking each exact source before replacement.
size_patch=added('8214-xe-shrinker-protect-only-small-active-vms.patch')
divisor_patch=added('8225-xe-shrinker-active-vm-ram-divisor.patch')
assert 'long limit = totalram_pages() / 8;' in size_patch
assert 'atomic_long_read(&vm->bound_pages) <= limit)' in size_patch
xe=xe.replace('struct drm_gpuvm_bo *vm_bo;','struct drm_gpuvm_bo *vm_bo;\n\tlong limit = totalram_pages() / 8;')
xe=xe.replace('now - last < window)','now - last < window &&\n\t\t    atomic_long_read(&vm->bound_pages) <= limit)')
assert 'int divisor = READ_ONCE(xe_modparam.shrink_active_ram_divisor);' in divisor_patch
xe=xe.replace('long limit = totalram_pages() / 8;','int divisor = READ_ONCE(xe_modparam.shrink_active_ram_divisor);\n\tlong limit = LONG_MAX;')
xe=xe.replace('\n\tdrm_gem_for_each_gpuvm_bo', '\n\tif (divisor)\n\t\tlimit = totalram_pages() /\n\t\t\t(divisor < 0 ? XE_SHRINK_ACTIVE_RAM_DIVISOR_AUTO : divisor);\n\n\tdrm_gem_for_each_gpuvm_bo')
swap=added('8230-mm-swap-in-lru-drain-for-synchronous-swap.patch')
swap=swap[swap.index('\tif (data_race'):].strip()
sched=function(SCHED.read_text(encoding='utf-8'),'bool update_entity_lag(')
used.append(SCHED)
header=r'''
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint32_t u32; typedef uint64_t u64; typedef int64_t s64;
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CHECK %s line %d\n",#x,__LINE__);exit(73);}}while(0)
#define ASSERT CHECK
struct page {u64 offset;unsigned char bytes[4096];};
struct bio_vec {struct page *bv_page;u32 bv_offset,bv_len;};
struct bio {struct bio_vec vec;int bi_iter;};
struct btrfs_bio {struct bio bio;};
struct compressed_bio {struct btrfs_bio *orig_bbio;u64 start;};
#define bio_iter_iovec(bio,iter) ((bio)->vec)
#define page_offset(page) ((page)->offset)
#define bvec_kmap_local(vec) ((void*)((vec)->bv_page->bytes+(vec)->bv_offset))
struct xe_vm {u64 last_exec_ns;long bound_pages;bool fault;};
struct drm_gpuvm_bo {struct xe_vm *vm;struct drm_gpuvm_bo *next;};
struct gem {struct drm_gpuvm_bo *head;};
struct xe_bo {struct {struct gem base;}ttm;};
static struct {unsigned shrink_active_ms;int shrink_active_ram_divisor;}xe_modparam={1000,-1};
static u64 fixture_ns=2000000000; static long fixture_pages=1000;
#define NSEC_PER_MSEC 1000000ULL
#define XE_SHRINK_ACTIVE_RAM_DIVISOR_AUTO 5
#define READ_ONCE(x) (x)
#define totalram_pages() fixture_pages
#define drm_gem_for_each_gpuvm_bo(it,baseptr) for((it)=(baseptr)->head;(it);(it)=(it)->next)
#define gpuvm_to_vm(x) (x)
#define atomic64_read(x) (*(x))
#define atomic_long_read(x) (*(x))
#define ktime_get_ns() fixture_ns
#define xe_vm_in_fault_mode(vm) ((vm)->fault)
struct swap_info {int flags;};struct vm_fault {int flags;};struct folio {bool ksm,lru;};
#define SWP_SYNCHRONOUS_IO 1
#define FAULT_FLAG_WRITE 1
#define data_race(x) (x)
#define folio_test_ksm(f) ((f)->ksm)
#define folio_test_lru(f) ((f)->lru)
static int drain_calls;
#define lru_add_drain() (drain_calls++)
struct sched_entity {bool sched_delayed;u64 exec_start,slice,vruntime;s64 vlag;};
struct cfs_rq {struct sched_entity *curr;u64 avruntime,clock;};
static u64 sysctl_sched_base_slice=8000;
static bool delay_zero=true;
#define avg_vruntime(rq) ((rq)->avruntime)
#define entity_lag(rq,se,v) ((s64)((v)-(se)->vruntime))
#define sched_feat(x) delay_zero
#define min(a,b) ((a)<(b)?(a):(b))
#define max(a,b) ((a)>(b)?(a):(b))
#define min_t(t,a,b) min((t)(a),(t)(b))
#define rq_of(rq) (rq)
#define rq_clock_task(rq) ((rq)->clock)
/* Equal baseline entity weights: virtual delta equals real delta. */
#define calc_delta_fair(delta,se) (delta)
'''
main=r'''
static void map_case(const char*name,u64 pageoff,u32 voff,u32 len,u64 start,u32 decompressed,u32 expected,int expected_offset){
 struct page p={.offset=pageoff};struct btrfs_bio bb={.bio={.vec={&p,voff,len}}};
 struct compressed_bio cb={.orig_bbio=&bb,.start=start};void *addr=NULL;
 u32 length=zstd_map_dest(&cb,decompressed,&addr);
 int offset=addr?(int)((unsigned char*)addr-p.bytes):-1;
 CHECK(length==expected && offset==expected_offset);
 if(addr){memset(addr,0x5a,length);CHECK(p.bytes[offset]==0x5a && p.bytes[offset+length-1]==0x5a);}
 printf("{\"case\":\"%s\",\"writable_or_skip_bytes\":%u,\"page_offset\":%d}\n",name,length,offset);
}
static void xe_case(const char*name,int divisor,u64 last,long pages,bool fault,bool expected){
 struct xe_vm vm={last,pages,fault};struct drm_gpuvm_bo link={&vm,NULL};struct xe_bo bo={.ttm={.base={&link}}};
 xe_modparam.shrink_active_ram_divisor=divisor;
 bool actual=xe_bo_bound_to_active_vm(&bo);CHECK(actual==expected);
 printf("{\"case\":\"%s\",\"divisor\":%d,\"pages\":%ld,\"protected\":%d}\n",name,divisor,pages,actual);
}
int main(void){
 map_case("BT01-prefix",4096,0,4096,0,0,4096,-1);
 map_case("BT02-full-page",4096,0,4096,0,4096,4096,0);
 map_case("BT03-last-byte",4096,0,4096,0,8191,1,4095);
 map_case("BT04-subpage",4096,512,1024,4096,512,1024,512);
 map_case("BT05-gap",12288,0,4096,0,8192,4096,-1);
 map_case("BT06-underflow-prefix",0,0,4096,(u64)-4096,0,4096,-1);
 map_case("BT07-underflow-page",0,0,4096,(u64)-4096,4096,4096,0);
 for(int mask=0;mask<16;mask++){
  struct swap_info info={mask&1};struct swap_info *si=&info;
  struct vm_fault fault={!!(mask&2)};struct vm_fault *vmf=&fault;
  struct folio f={!!(mask&4),!!(mask&8)};struct folio *folio=&f;
  drain_calls=0;
  SWAP_BODY
  CHECK(drain_calls==(mask==3));
  printf("{\"case\":\"SW%02d\",\"synchronous\":%d,\"write\":%d,\"ksm\":%d,\"on_lru\":%d,\"drain_calls\":%d}\n",mask,info.flags,fault.flags,f.ksm,f.lru,drain_calls);
 }
 xe_case("XE01-auto-boundary",-1,1500000000,200,false,true);
 xe_case("XE02-auto-too-large",-1,1500000000,201,false,false);
 xe_case("XE03-old-eighth",8,1500000000,200,false,false);
 xe_case("XE04-no-size-limit",0,1500000000,999,false,true);
 xe_case("XE05-window-exact",-1,1000000000,100,false,false);
 xe_case("XE06-window-inside",-1,1000000001,100,false,true);
 xe_case("XE07-never-submitted",-1,0,100,false,false);
 xe_case("XE08-fault-mode",-1,1500000000,100,true,false);
 xe_modparam.shrink_active_ms=0;
 xe_case("XE09-disabled",-1,1500000000,100,false,false);
 for(int i=0;i<5;i++){
  struct sched_entity se={true,10000,8000,1000,-10};
  struct cfs_rq rq={.curr=NULL,.avruntime=6000,.clock=(i==0?11999:12000)};
  bool wakeup=i!=2;
  if(i==3)rq.curr=&se;
  if(i==4)se.exec_start=0;
  bool changed=update_entity_lag(&rq,&se,wakeup);
  s64 expected=i==1?1000:0;
  CHECK(se.vlag==expected && changed);
  printf("{\"case\":\"SC%02d\",\"positive_lag\":%lld,\"wakeup\":%d}\n",i,(long long)se.vlag,wakeup);
 }
 return 0;
}
'''.replace('SWAP_BODY',swap)
code=header+'\n'+btrfs+'\n'+xe+'\n'+sched+'\n'+main
(OUT/'boundary-fixture.c').write_text(code,encoding='utf-8')
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe'
exe=OUT/'boundary-fixture.exe'
command=[str(zig),'cc','-target','x86_64-windows-gnu','-O1','-Wall','-Wextra','-o',str(exe),str(OUT/'boundary-fixture.c')]
build=subprocess.run(command,capture_output=True,text=True,env=env)
(OUT/'build.json').write_text(json.dumps(dict(command=command,exit_code=build.returncode,stdout=build.stdout,stderr=build.stderr),indent=2),encoding='utf-8')
assert build.returncode==0,build.stderr
run=subprocess.run([str(exe)],capture_output=True,text=True)
rows=[json.loads(line) for line in run.stdout.splitlines()]
record=dict(sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in used},
            adaptation='Original function/branch text; mocked kernel containers, memory mapping and clock. Scheduler helpers supply equal-weight virtual time. Function boundaries only.',
            executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),exit_code=run.returncode,stderr=run.stderr,cases=rows)
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert run.returncode==0,run.stderr
assert len(rows)==37,len(rows)
assert json.loads((OUT/'results.json').read_text(encoding='utf-8'))==record
print(json.dumps(record,indent=2))
