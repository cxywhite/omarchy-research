/* systemd 2a622db source-excerpt replay. No signal or kill APIs. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if(!(x)) { fprintf(stderr,"CHECK FAILED %s:%d\n",#x,__LINE__); exit(73); } } while(0)
#define LESS_BY(a,b) ((a)>(b)?(a)-(b):0)
#define CMP(a,b) (((a)>(b))-((a)<(b)))
typedef struct {uint64_t mem_total,mem_used,swap_total,swap_used;} OomdSystemContext;
typedef struct {const char *name;uint64_t swap_usage,current_memory_usage,last_pgscan,pgscan;int preference;} OomdCGroupContext;
/* Copied from src/oom/oomd-util.c, with systemd's assert removed. */
static bool oomd_mem_available_below(const OomdSystemContext *ctx,int threshold_permyriad) {
 uint64_t mem_threshold;
 mem_threshold=ctx->mem_total*threshold_permyriad/(uint64_t)10000;
 return LESS_BY(ctx->mem_total,ctx->mem_used)<mem_threshold;
}
static bool oomd_swap_free_below(const OomdSystemContext *ctx,int threshold_permyriad) {
 uint64_t swap_threshold;
 swap_threshold=ctx->swap_total*threshold_permyriad/(uint64_t)10000;
 return (ctx->swap_total-ctx->swap_used)<swap_threshold;
}
static uint64_t oomd_pgscan_rate(const OomdCGroupContext *c) {
 uint64_t last_pgscan=c->last_pgscan;
 if(c->last_pgscan>c->pgscan) last_pgscan=0;
 return c->pgscan-last_pgscan;
}
/* Copied from src/oom/oomd-util.h; context fields reduced to those accessed. */
static int compare_pgscan_rate_and_memory_usage(OomdCGroupContext *const *c1,OomdCGroupContext *const *c2) {
 uint64_t diff1,diff2;int r;
 r=CMP((*c1)->preference,(*c2)->preference);
 if(r!=0)return r;
 diff1=oomd_pgscan_rate(*c1);diff2=oomd_pgscan_rate(*c2);
 r=CMP(diff2,diff1);if(r!=0)return r;
 return CMP((*c2)->current_memory_usage,(*c1)->current_memory_usage);
}
static int compare_swap_usage(OomdCGroupContext *const *c1,OomdCGroupContext *const *c2) {
 int r=CMP((*c1)->preference,(*c2)->preference);
 if(r!=0)return r;
 return CMP((*c2)->swap_usage,(*c1)->swap_usage);
}
static int swap_qsort(const void *x,const void *y) {
 return compare_swap_usage((OomdCGroupContext *const *)x,(OomdCGroupContext *const *)y);
}
static int pressure_qsort(const void *x,const void *y) {
 return compare_pgscan_rate_and_memory_usage((OomdCGroupContext *const *)x,(OomdCGroupContext *const *)y);
}
int main(void) {
 OomdSystemContext system={.mem_total=10000,.swap_total=10000};
 int occupancy[4][2]={{8999,9001},{9001,8999},{9000,9000},{9001,9001}};
 for(int i=0;i<4;i++) {
  system.mem_used=occupancy[i][0];system.swap_used=occupancy[i][1];
  bool trigger=oomd_mem_available_below(&system,1000)&&oomd_swap_free_below(&system,1000);
  CHECK(trigger==(i==3));
  printf("{\"case\":\"swap-trigger-%d\",\"ram_used\":%d,\"swap_used\":%d,\"trigger\":%d}\n",i,occupancy[i][0],occupancy[i][1],trigger);
 }
 OomdCGroupContext c[5]={{"below-5pct",499,0,0,0,0},{"equal-5pct",500,0,0,0,0},
                           {"above-5pct",501,0,0,0,0},{"normal-high",800,0,0,0,0},
                           {"avoid-higher",900,0,0,0,1}};
 OomdCGroupContext *by_swap[5]={&c[0],&c[1],&c[2],&c[3],&c[4]};
 qsort(by_swap,5,sizeof(by_swap[0]),swap_qsort);
 OomdCGroupContext *selected=NULL;
 for(int i=0;i<5;i++) if(by_swap[i]->swap_usage>500){selected=by_swap[i];break;}
 CHECK(selected==&c[3]);
 CHECK(c[1].swap_usage==500 && !(c[1].swap_usage>500));
 printf("{\"case\":\"swap-candidate\",\"threshold\":500,\"selected\":\"%s\",\"avoid_candidate\":\"%s\"}\n",selected->name,c[4].name);
 OomdCGroupContext d[3]={{"more-swap-no-reclaim",900,100,10,10,0},
                          {"highest-pgscan",30,120,100,150,0},
                          {"avoid-highest",20,400,0,100,1}};
 OomdCGroupContext *by_pressure[3]={&d[0],&d[1],&d[2]};
 qsort(by_pressure,3,sizeof(by_pressure[0]),pressure_qsort);
 CHECK(by_pressure[0]==&d[1]);
 printf("{\"case\":\"pressure-ranking\",\"selected\":\"%s\",\"pgscan_delta\":%llu}\n",by_pressure[0]->name,(unsigned long long)oomd_pgscan_rate(by_pressure[0]));
 /* Excerpt of util pressure duration and manager reclaim recency branch. */
 int limit=60,avg=61,duration=10,reclaim_window=30;
 for(int i=0;i<4;i++) {
  int seconds_above=(int[]){9,10,10,10}[i];
  int seconds_since_reclaim=(int[]){0,0,31,30}[i];
  bool select=avg>limit && seconds_above>=duration && seconds_since_reclaim<=reclaim_window;
  CHECK(select==(i==1 || i==3));
  printf("{\"case\":\"pressure-trigger-%d\",\"above_seconds\":%d,\"reclaim_ago_seconds\":%d,\"candidate_search\":%d}\n",i,seconds_above,seconds_since_reclaim,select);
 }
 return 0;
}
