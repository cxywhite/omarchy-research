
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

static void before_recovery(struct zone *zone){
	if (test_bit(ZONE_BELOW_HIGH, &zone->flags) &&
	    zone_watermark_ok(zone, 0, high_wmark_pages(zone),
			      ZONE_MOVABLE, 0)) {
		struct pglist_data *pgdat = zone->zone_pgdat;
		clear_bit(ZONE_BELOW_HIGH, &zone->flags);

		/*
		 * Assume that memory pressure on this node is gone and may be
		 * in a reclaimable state. If a memory fallback node exists,
		 * direct reclaim may not have been triggered, causing a
		 * 'hopeless node' to stay in that state for a while.  Let
		 * kswapd work again by resetting kswapd_failures.
		 */
		if (kswapd_test_hopeless(pgdat) &&
		    num_node_state(N_MEMORY) > 1)
			kswapd_clear_hopeless(pgdat, KSWAPD_CLEAR_HOPELESS_PCP);
	}
}
static void after_recovery(struct zone *zone){
	if (test_bit(ZONE_BELOW_HIGH, &zone->flags) &&
	    zone_watermark_ok(zone, 0, high_wmark_pages(zone),
			      ZONE_MOVABLE, 0)) {
		struct pglist_data *pgdat = zone->zone_pgdat;
		clear_bit(ZONE_BELOW_HIGH, &zone->flags);

		/*
		 * Assume that memory pressure on this node is gone and may be
		 * in a reclaimable state. If a memory fallback node exists,
		 * direct reclaim may not have been triggered, causing a
		 * 'hopeless node' to stay in that state for a while.  Let
		 * kswapd work again by resetting kswapd_failures.
		 */
		if (static_branch_unlikely(&kswapd_reset_on_recovery) ?
		    atomic_read(&pgdat->kswapd_failures) :
		    (kswapd_test_hopeless(pgdat) &&
		     num_node_state(N_MEMORY) > 1))
			kswapd_clear_hopeless(pgdat, KSWAPD_CLEAR_HOPELESS_PCP);
	}
}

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
