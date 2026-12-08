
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
static int before_walk(struct xe_shrinker *shrinker,
			    struct ttm_operation_ctx *ctx,
			    const struct xe_bo_shrink_flags flags,
			    unsigned long to_scan, unsigned long *scanned,
			    unsigned long *freed)
{
	bool no_wait_gpu = true;
	struct xe_bo_shrink_flags save_flags = flags;
	int ret;

	swap(no_wait_gpu, ctx->no_wait_gpu);
	save_flags.writeback = false;
	ret = walk_before_call(shrinker, ctx, save_flags, to_scan, scanned,
				 freed);
	swap(no_wait_gpu, ctx->no_wait_gpu);
	if (ret || *scanned >= to_scan)
		return ret;

	if (!ctx->no_wait_gpu) {
		ret = walk_before_call(shrinker, ctx, save_flags, to_scan, scanned,
					 freed);
		if (ret || *scanned >= to_scan)
			return ret;
	}

	if (flags.writeback)
		ret = walk_before_call(shrinker, ctx, flags, to_scan, scanned,
					 freed);

	return ret;
}
static int after_walk(struct xe_shrinker *shrinker,
			    struct ttm_operation_ctx *ctx,
			    const struct xe_bo_shrink_flags flags,
			    unsigned long to_scan, unsigned long *scanned,
			    unsigned long *freed)
{
	bool no_wait_gpu = true;
	struct xe_bo_shrink_flags save_flags = flags;
	bool all_kept;
	int ret;

	swap(no_wait_gpu, ctx->no_wait_gpu);
	save_flags.writeback = false;
	ret = walk_after_call(shrinker, ctx, save_flags, to_scan, scanned,
				 freed, &all_kept);
	swap(no_wait_gpu, ctx->no_wait_gpu);
	if (ret || *scanned >= to_scan || all_kept)
		return ret;

	if (!ctx->no_wait_gpu) {
		ret = walk_after_call(shrinker, ctx, save_flags, to_scan, scanned,
					 freed, &all_kept);
		if (ret || *scanned >= to_scan)
			return ret;
	}

	if (flags.writeback)
		ret = walk_after_call(shrinker, ctx, flags, to_scan, scanned,
					 freed, &all_kept);

	return ret;
}
static bool xe_shrinker_kswapd_failed(int nid)
{
	return node_online(nid) && atomic_read(&NODE_DATA(nid)->kswapd_failures);
}
void xe_bo_update_bulk_unkept(struct xe_bo *bo)
{
	bool unkept;

	if (!bo->vm)
		return;

	xe_bo_assert_held(bo);
	unkept = bo->ttm.bulk_move &&
		 (!bo->vm_mapped || bo->purgeable.state == XE_MADV_PURGEABLE_DONTNEED);
	if (unkept == bo->bulk_unkept)
		return;

	bo->bulk_unkept = unkept;
	if (unkept)
		bo->vm->bulk_unkept++;
	else
		bo->vm->bulk_unkept--;
}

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
