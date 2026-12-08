/* Minimal userspace environment for exact functions from patches 8206/8207.
 * Source references and adaptation are recorded in the associated analysis.
 */
#include <assert.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#undef assert
#define assert(condition) do { if (!(condition)) { fprintf(stderr, "CHECK FAILED: %s at line %d\n", #condition, __LINE__); exit(73); } } while (0)
#define BIT(n) (1u << (n))
#define __GFP_NOFAIL BIT(15)
#define __GFP_NORETRY BIT(16)
#define __GFP_RETRY_MAYFAIL BIT(14)
#define GFP_TRANSHUGE_LIGHT (BIT(1)|BIT(3)|BIT(6)|BIT(7)|BIT(13)|BIT(18)|BIT(19)|BIT(20))
typedef unsigned int gfp_t;
enum kswapd_opportunistic_compaction_type {
 KSWAPD_UNSET_OPPORTUNISTIC_COMPACTION=0,
 KSWAPD_NO_OPPORTUNISTIC_COMPACTION=1,
 KSWAPD_OPPORTUNISTIC_COMPACTION=2
};
#define KSWAPD_REQUEST_HINT_MASK 3
#define KSWAPD_REQUEST_ORDER_SHIFT 2
static inline int kswapd_request(int order, enum kswapd_opportunistic_compaction_type hint) {
 return (order << KSWAPD_REQUEST_ORDER_SHIFT) | hint;
}
static inline int kswapd_request_order(int request) { return request >> KSWAPD_REQUEST_ORDER_SHIFT; }
static inline enum kswapd_opportunistic_compaction_type kswapd_request_hint(int request) {
 return request & KSWAPD_REQUEST_HINT_MASK;
}
typedef struct { atomic_int value; int fail_once; int injected; int attempts; } atomic_t;
typedef struct { atomic_t kswapd_request; } pg_data_t;
static int atomic_read(atomic_t *a) { return atomic_load(&a->value); }
static bool atomic_try_cmpxchg(atomic_t *a, int *expected, int desired) {
 a->attempts++;
 if (a->fail_once) {
  a->fail_once=0;
  atomic_store(&a->value,a->injected);
  *expected=a->injected;
  return false;
 }
 return atomic_compare_exchange_strong(&a->value,expected,desired);
}
#define max(a,b) ((a) > (b) ? (a) : (b))
enum kswapd_vote { KSWAPD_VOTE_NONE, KSWAPD_VOTE_NO_OPPORTUNISTIC, KSWAPD_VOTE_OPPORTUNISTIC };
/* Body copied from 8206 mm/vmscan.c; the atomic shim forces a CAS retry. */
static void kswapd_request_fold(pg_data_t *pgdat, int order, enum kswapd_vote vote) {
 int old = atomic_read(&pgdat->kswapd_request);
 int new;
 do {
  enum kswapd_opportunistic_compaction_type hint = kswapd_request_hint(old);
  int req_order = max(kswapd_request_order(old),order);
  if (vote == KSWAPD_VOTE_NO_OPPORTUNISTIC)
   hint = KSWAPD_NO_OPPORTUNISTIC_COMPACTION;
  else if (vote == KSWAPD_VOTE_OPPORTUNISTIC && hint == KSWAPD_UNSET_OPPORTUNISTIC_COMPACTION)
   hint = KSWAPD_OPPORTUNISTIC_COMPACTION;
  new=kswapd_request(req_order,hint);
  if (new == old) return;
 } while (!atomic_try_cmpxchg(&pgdat->kswapd_request,&old,new));
}
/* Body copied from 8207 mm/internal.h. */
static inline bool gfp_opportunistic_compaction(gfp_t gfp_flags, int order) {
 if (!order || (gfp_flags & __GFP_NOFAIL)) return false;
 if ((gfp_flags & GFP_TRANSHUGE_LIGHT) == GFP_TRANSHUGE_LIGHT) return true;
 return !!(gfp_flags & (__GFP_NORETRY | __GFP_RETRY_MAYFAIL));
}
static void classification(void) {
 assert(!gfp_opportunistic_compaction(__GFP_NORETRY,0));
 assert(gfp_opportunistic_compaction(__GFP_NORETRY,9));
 assert(gfp_opportunistic_compaction(__GFP_RETRY_MAYFAIL,9));
 assert(!gfp_opportunistic_compaction(__GFP_NOFAIL|__GFP_NORETRY,9));
 assert(gfp_opportunistic_compaction(GFP_TRANSHUGE_LIGHT,9));
 for(int bit=0;bit<32;bit++) if(GFP_TRANSHUGE_LIGHT & BIT(bit))
  assert(!gfp_opportunistic_compaction(GFP_TRANSHUGE_LIGHT & ~BIT(bit),9));
 printf("{\"case\":\"classification\",\"mask\":%u,\"required_bits\":8,\"result\":\"pass\"}\n",GFP_TRANSHUGE_LIGHT);
}
int main(int argc, char **argv) {
 if (argc == 2 && !strcmp(argv[1], "--selftest-fail")) assert(0);
 classification();
 pg_data_t pg = {0};
 kswapd_request_fold(&pg,9,KSWAPD_VOTE_OPPORTUNISTIC);
 kswapd_request_fold(&pg,2,KSWAPD_VOTE_NO_OPPORTUNISTIC);
 assert(atomic_read(&pg.kswapd_request)==kswapd_request(9,KSWAPD_NO_OPPORTUNISTIC_COMPACTION));
 printf("{\"case\":\"no-vote-sticky\",\"order\":%d,\"hint\":%d}\n",kswapd_request_order(atomic_read(&pg.kswapd_request)),kswapd_request_hint(atomic_read(&pg.kswapd_request)));
 int consumed=atomic_exchange(&pg.kswapd_request.value,kswapd_request(0,KSWAPD_UNSET_OPPORTUNISTIC_COMPACTION));
 assert(consumed==kswapd_request(9,KSWAPD_NO_OPPORTUNISTIC_COMPACTION));
 kswapd_request_fold(&pg,4,KSWAPD_VOTE_NONE);
 assert(atomic_read(&pg.kswapd_request)==kswapd_request(4,KSWAPD_UNSET_OPPORTUNISTIC_COMPACTION));
 printf("{\"case\":\"atomic-consume\",\"consumed\":%d,\"next\":%d}\n",consumed,atomic_read(&pg.kswapd_request));
 atomic_store(&pg.kswapd_request.value,kswapd_request(1,KSWAPD_OPPORTUNISTIC_COMPACTION));
 pg.kswapd_request.fail_once=1;
 pg.kswapd_request.injected=kswapd_request(11,KSWAPD_NO_OPPORTUNISTIC_COMPACTION);
 pg.kswapd_request.attempts=0;
 kswapd_request_fold(&pg,5,KSWAPD_VOTE_OPPORTUNISTIC);
 assert(atomic_read(&pg.kswapd_request)==pg.kswapd_request.injected);
 assert(pg.kswapd_request.attempts==1);
 printf("{\"case\":\"forced-cas-conflict\",\"request\":%d,\"attempts\":%d}\n",atomic_read(&pg.kswapd_request),pg.kswapd_request.attempts);
 atomic_store(&pg.kswapd_request.value,kswapd_request(1,KSWAPD_UNSET_OPPORTUNISTIC_COMPACTION));
 pg.kswapd_request.fail_once=1;
 pg.kswapd_request.injected=kswapd_request(7,KSWAPD_OPPORTUNISTIC_COMPACTION);
 pg.kswapd_request.attempts=0;
 kswapd_request_fold(&pg,5,KSWAPD_VOTE_NO_OPPORTUNISTIC);
 assert(atomic_read(&pg.kswapd_request)==kswapd_request(7,KSWAPD_NO_OPPORTUNISTIC_COMPACTION));
 assert(pg.kswapd_request.attempts==2);
 printf("{\"case\":\"cas-retry\",\"request\":%d,\"attempts\":%d}\n",atomic_read(&pg.kswapd_request),pg.kswapd_request.attempts);
 return 0;
}
