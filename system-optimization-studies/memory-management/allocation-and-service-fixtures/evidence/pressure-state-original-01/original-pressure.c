
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
typedef uint64_t usec_t;
typedef struct {struct {uint64_t avg10;}memory_pressure;uint64_t mem_pressure_limit,mem_pressure_limit_hit_start,mem_pressure_duration_usec;}OomdCGroupContext;
typedef struct {OomdCGroupContext *item;}Hashmap;
typedef struct {int count;}Set;
static Set storage;static usec_t clock_usec;
#define assert(x) do{if(!(x)){fprintf(stderr,"check %s line %d\n",#x,__LINE__);exit(73);}}while(0)
#define _cleanup_set_free_
#define ENOMEM 12
#define CLOCK_MONOTONIC 1
#define now(clock) clock_usec
#define HASHMAP_FOREACH_KEY(ctx,key,h) for(int i=0;i<1;i++)if(((ctx)=(h)->item,(key)=NULL,1))
#define TAKE_PTR(p) (p)
static Set *set_new(void*p){(void)p;storage.count=0;return &storage;}
static int set_put(Set*s,OomdCGroupContext*c){(void)c;s->count++;return 1;}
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
 int t[]={100,101,110,111,121,122,132,133,134,144,154,160,161,171};
 int pressure[]={49,55,55,55,55,61,61,49,61,61,61,60,61,61};
 int expected[2][14]={{0,0,0,0,1,1,1,0,0,0,1,1,1,1},{0,0,0,0,0,0,1,0,0,1,1,0,0,1}};
 for(int policy=0;policy<2;policy++){
  OomdCGroupContext c={.mem_pressure_limit=policy?60:50,.mem_pressure_duration_usec=(policy?10:20)*1000000ULL};
  Hashmap h={&c};Set *selected=NULL;
  for(int i=0;i<14;i++){
   clock_usec=t[i]*1000000ULL;c.memory_pressure.avg10=pressure[i];
   int got=oomd_pressure_above(&h,&selected);assert(got==expected[policy][i]);
   printf("{\"policy\":\"%s\",\"time_seconds\":%d,\"pressure_percent\":%d,\"hit_start_seconds\":%llu,\"selected\":%d}\n",policy?"omarchy-60-10":"baseline-50-20",t[i],pressure[i],(unsigned long long)(c.mem_pressure_limit_hit_start/1000000),got);
  }
 }
 return 0;
}
