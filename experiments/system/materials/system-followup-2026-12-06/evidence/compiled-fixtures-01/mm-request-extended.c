/* Extend the preserved fixture with a complete relevant flag truth table. */
#define main initial_fixture_main
#include "mm-request-fixture.c"
#undef main
static unsigned random_state=20261206;
static unsigned next_random(void){random_state^=random_state<<13;random_state^=random_state>>17;random_state^=random_state<<5;return random_state;}
int main(int argc,char **argv){
 if(argc>1)return initial_fixture_main(argc,argv);
 initial_fixture_main(argc,argv);
 unsigned bits[]={BIT(1),BIT(3),BIT(6),BIT(7),BIT(13),BIT(18),BIT(19),BIT(20),__GFP_NORETRY,__GFP_RETRY_MAYFAIL,__GFP_NOFAIL};
 int orders[]={0,1,9},differences=0,total=0;
 for(unsigned subset=0;subset<2048;subset++){
  unsigned flags=0;for(int bit=0;bit<11;bit++)if(subset & BIT(bit))flags|=bits[bit];
  for(int j=0;j<3;j++){
   int order=orders[j];
   bool before=order && !(flags&__GFP_NOFAIL) && (flags&(__GFP_NORETRY|__GFP_RETRY_MAYFAIL));
   bool expected=order && !(subset & BIT(10)) && ((subset & (BIT(8)|BIT(9))) || (subset&255)==255);
   bool after=gfp_opportunistic_compaction(flags,order);
   assert(after==expected);differences+=(before!=after);total++;
   printf("{\"case\":\"classification-grid\",\"flags\":%u,\"order\":%d,\"before_8207\":%d,\"after_8207\":%d}\n",flags,order,before,after);
  }
 }
 assert(total==6144 && differences==2);
 for(int batch=0;batch<10000;batch++){
  pg_data_t p={0};int highest=0;bool no=false,yes=false;
  int count=1+(next_random()%8);
  for(int i=0;i<count;i++){
   int order=next_random()%12;enum kswapd_vote vote=next_random()%3;
   if(order>highest)highest=order;
   no|=vote==KSWAPD_VOTE_NO_OPPORTUNISTIC;yes|=vote==KSWAPD_VOTE_OPPORTUNISTIC;
   kswapd_request_fold(&p,order,vote);
  }
  int got=atomic_exchange(&p.kswapd_request.value,0);
  assert(kswapd_request_order(got)==highest);
  assert(kswapd_request_hint(got)==(no?1:yes?2:0));
  assert(atomic_read(&p.kswapd_request)==0);
 }
 /* Force a wakeup between the old separate hint exchange and order reset. */
 int old_order=9;atomic_int old_hint=2;
 int consumed_order=old_order;
 int consumed_hint=atomic_exchange(&old_hint,0);
 if(old_order<5)old_order=5;
 atomic_store(&old_hint,1);
 old_order=0;
 pg_data_t p={0};atomic_store(&p.kswapd_request.value,kswapd_request(9,2));
 int consumed=atomic_exchange(&p.kswapd_request.value,0);
 kswapd_request_fold(&p,5,KSWAPD_VOTE_NO_OPPORTUNISTIC);
 assert(consumed_order==9 && consumed_hint==2 && consumed==kswapd_request(9,2));
 assert(old_order==0 && kswapd_request_order(atomic_read(&p.kswapd_request))==5);
 printf("{\"case\":\"split-handoff-interleaving\",\"incoming_order\":5,\"old_pending_order\":%d,\"new_pending_order\":%d,\"new_pending_hint\":%d}\n",old_order,kswapd_request_order(atomic_read(&p.kswapd_request)),kswapd_request_hint(atomic_read(&p.kswapd_request)));
 printf("{\"case\":\"batch-reference-model\",\"seed\":20261206,\"batches\":10000,\"flag_cases\":%d,\"changed_classifications\":%d}\n",total,differences);
 return 0;
}
