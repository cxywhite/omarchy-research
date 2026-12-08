
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
typedef uint64_t usec_t;
typedef struct {struct {uint64_t avg10;}memory_pressure;uint64_t mem_pressure_limit,mem_pressure_limit_hit_start,mem_pressure_duration_usec;}OomdCGroupContext;
typedef struct {OomdCGroupContext *items[2];}Hashmap;
typedef struct {int count;OomdCGroupContext *selected[2];}Set;
static Set storage;static usec_t clock_usec;
#define assert(x) do{if(!(x)){fprintf(stderr,"check %s line %d\n",#x,__LINE__);exit(73);}}while(0)
#define _cleanup_set_free_
#define ENOMEM 12
#define CLOCK_MONOTONIC 1
#define now(clock) clock_usec
#define HASHMAP_FOREACH_KEY(ctx,key,h) for(int i=0;i<2;i++)if(((ctx)=(h)->items[i],(key)=NULL,1))
#define TAKE_PTR(p) (p)
static Set *set_new(void*p){(void)p;storage.count=0;return &storage;}
static int set_put(Set*s,OomdCGroupContext*c){s->selected[s->count++]=c;return 1;}
static bool set_isempty(Set*s){return !s->count;}
int oomd_pressure_above(Hashmap *h, Set **ret) {
        _cleanup_set_free_ Set *targets = NULL;
        OomdCGroupContext *ctx;
        char *key;
        int r;

        assert(h);
        assert(ret);

        targets = set_new(/* hash_ops= */ NULL);
        if (!targets)
                return -ENOMEM;

        HASHMAP_FOREACH_KEY(ctx, key, h) {
                if (ctx->memory_pressure.avg10 > ctx->mem_pressure_limit) {
                        usec_t diff;

                        if (ctx->mem_pressure_limit_hit_start == 0)
                                ctx->mem_pressure_limit_hit_start = now(CLOCK_MONOTONIC);

                        diff = now(CLOCK_MONOTONIC) - ctx->mem_pressure_limit_hit_start;
                        if (diff >= ctx->mem_pressure_duration_usec) {
                                r = set_put(targets, ctx);
                                if (r < 0)
                                        return -ENOMEM;
                        }
                } else
                        ctx->mem_pressure_limit_hit_start = 0;
        }

        if (!set_isempty(targets)) {
                *ret = TAKE_PTR(targets);
                return 1;
        }

        *ret = NULL;
        return 0;
}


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
