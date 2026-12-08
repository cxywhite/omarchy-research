
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
typedef uint64_t u64;typedef int64_t s64;
struct load_weight{uint64_t weight;};
struct cfs_rq;
struct sched_entity{struct load_weight h_load;s64 vlag;u64 deadline,vruntime,vprot;bool rel_deadline;struct load_weight load;struct sched_entity *parent;struct cfs_rq *owner;bool on_rq,sched_delayed;};
struct cfs_rq{struct sched_entity *curr;u64 avruntime;unsigned h_nr_queued;struct load_weight load;bool h_curr;};
#define CHECK(x) do{if(!(x)){fprintf(stderr,"check %s line %d\n",#x,__LINE__);exit(73);}}while(0)
#define div64_long(n,d) ((s64)(n)/(s64)(d))
#define avg_vruntime(rq) ((rq)->avruntime)
#define entity_lag(rq,se,v) ((s64)((v)-(se)->vruntime))
#define update_load_set(load,value) ((load)->weight=(value))
#define vruntime_cmp(a,op,b) ((s64)((a)-(b))<0)
static int dequeues,enqueues;
#define __dequeue_entity(rq,se) (dequeues++)
#define __enqueue_entity(rq,se) (enqueues++)
static inline bool protect_slice(struct sched_entity *se)
{
	return vruntime_cmp(se->vruntime, "<", se->vprot);
}
static inline void cancel_protect_slice(struct sched_entity *se)
{
	if (protect_slice(se))
		se->vprot = se->vruntime;
}
static void
rescale_entity(struct sched_entity *se, uint64_t weight, bool rel_vprot)
{
	int64_t old_weight = se->h_load.weight;

	/*
	 * VRUNTIME
	 * --------
	 *
	 * COROLLARY #1: The virtual runtime of the entity needs to be
	 * adjusted if re-weight at !0-lag point.
	 *
	 * Proof: For contradiction assume this is not true, so we can
	 * re-weight without changing vruntime at !0-lag point.
	 *
	 *             Weight	VRuntime   Avg-VRuntime
	 *     before    w          v            V
	 *      after    w'         v'           V'
	 *
	 * Since lag needs to be preserved through re-weight:
	 *
	 *	lag = (V - v)*w = (V'- v')*w', where v = v'
	 *	==>	V' = (V - v)*w/w' + v		(1)
	 *
	 * Let W be the total weight of the entities before reweight,
	 * since V' is the new weighted average of entities:
	 *
	 *	V' = (WV + w'v - wv) / (W + w' - w)	(2)
	 *
	 * by using (1) & (2) we obtain:
	 *
	 *	(WV + w'v - wv) / (W + w' - w) = (V - v)*w/w' + v
	 *	==> (WV-Wv+Wv+w'v-wv)/(W+w'-w) = (V - v)*w/w' + v
	 *	==> (WV - Wv)/(W + w' - w) + v = (V - v)*w/w' + v
	 *	==>	(V - v)*W/(W + w' - w) = (V - v)*w/w' (3)
	 *
	 * Since we are doing at !0-lag point which means V != v, we
	 * can simplify (3):
	 *
	 *	==>	W / (W + w' - w) = w / w'
	 *	==>	Ww' = Ww + ww' - ww
	 *	==>	W * (w' - w) = w * (w' - w)
	 *	==>	W = w	(re-weight indicates w' != w)
	 *
	 * So the cfs_rq contains only one entity, hence vruntime of
	 * the entity @v should always equal to the cfs_rq's weighted
	 * average vruntime @V, which means we will always re-weight
	 * at 0-lag point, thus breach assumption. Proof completed.
	 *
	 *
	 * COROLLARY #2: Re-weight does NOT affect weighted average
	 * vruntime of all the entities.
	 *
	 * Proof: According to corollary #1, Eq. (1) should be:
	 *
	 *	(V - v)*w = (V' - v')*w'
	 *	==>    v' = V' - (V - v)*w/w'		(4)
	 *
	 * According to the weighted average formula, we have:
	 *
	 *	V' = (WV - wv + w'v') / (W - w + w')
	 *	   = (WV - wv + w'(V' - (V - v)w/w')) / (W - w + w')
	 *	   = (WV - wv + w'V' - Vw + wv) / (W - w + w')
	 *	   = (WV + w'V' - Vw) / (W - w + w')
	 *
	 *	==>  V'*(W - w + w') = WV + w'V' - Vw
	 *	==>	V' * (W - w) = (W - w) * V	(5)
	 *
	 * If the entity is the only one in the cfs_rq, then reweight
	 * always occurs at 0-lag point, so V won't change. Or else
	 * there are other entities, hence W != w, then Eq. (5) turns
	 * into V' = V. So V won't change in either case, proof done.
	 *
	 *
	 * So according to corollary #1 & #2, the effect of re-weight
	 * on vruntime should be:
	 *
	 *	v' = V' - (V - v) * w / w'		(4)
	 *	   = V  - (V - v) * w / w'
	 *	   = V  - vl * w / w'
	 *	   = V  - vl'
	 */
	se->vlag = div64_long(se->vlag * old_weight, weight);

	/*
	 * DEADLINE
	 * --------
	 *
	 * When the weight changes, the virtual time slope changes and
	 * we should adjust the relative virtual deadline accordingly.
	 *
	 *	d' = v' + (d - v)*w/w'
	 *	   = V' - (V - v)*w/w' + (d - v)*w/w'
	 *	   = V  - (V - v)*w/w' + (d - v)*w/w'
	 *	   = V  + (d - V)*w/w'
	 */
	if (se->rel_deadline)
		se->deadline = div64_long(se->deadline * old_weight, weight);

	if (rel_vprot)
		se->vprot = div64_long(se->vprot * old_weight, weight);
}
static void before_reweight(struct cfs_rq *cfs_rq, struct sched_entity *se,
			   uint64_t weight, bool on_rq)
{
	bool curr = cfs_rq->curr == se;
	bool rel_vprot = false;
	u64 avruntime = 0;

	if (se->h_load.weight == weight)
		return;

	if (on_rq) {
		avruntime = avg_vruntime(cfs_rq);
		se->vlag = entity_lag(cfs_rq, se, avruntime);
		se->deadline -= avruntime;
		se->rel_deadline = 1;
		if (curr && protect_slice(se)) {
			se->vprot -= avruntime;
			rel_vprot = true;
		}

		cfs_rq->h_nr_queued--;
		if (!curr)
			__dequeue_entity(cfs_rq, se);
	}

	rescale_entity(se, weight, rel_vprot);

	update_load_set(&se->h_load, weight);

	if (on_rq) {
		if (rel_vprot)
			se->vprot += avruntime;
		se->deadline += avruntime;
		se->rel_deadline = 0;
		se->vruntime = avruntime - se->vlag;



		if (!curr)
			__enqueue_entity(cfs_rq, se);
		cfs_rq->h_nr_queued++;
	}
}
static void after_reweight(struct cfs_rq *cfs_rq, struct sched_entity *se,
			   uint64_t weight, bool on_rq)
{
	bool curr = cfs_rq->curr == se;
	bool rel_vprot = false;
	u64 avruntime = 0;

	if (se->h_load.weight == weight)
		return;

	if (on_rq) {
		avruntime = avg_vruntime(cfs_rq);
		se->vlag = entity_lag(cfs_rq, se, avruntime);
		se->deadline -= avruntime;
		se->rel_deadline = 1;
		if (curr && protect_slice(se)) {
			se->vprot -= avruntime;
			rel_vprot = true;
		}

		cfs_rq->h_nr_queued--;
		if (!curr)
			__dequeue_entity(cfs_rq, se);
	}

	rescale_entity(se, weight, rel_vprot);

	update_load_set(&se->h_load, weight);

	if (on_rq) {
		se->deadline += avruntime;
		se->rel_deadline = 0;
		se->vruntime = avruntime - se->vlag;

		if (rel_vprot)
			se->vprot += avruntime;
		else if (curr)
			se->vprot = se->vruntime;

		if (!curr)
			__enqueue_entity(cfs_rq, se);
		cfs_rq->h_nr_queued++;
	}
}


#define NICE_0_LOAD (1ULL<<20)
#define MIN_SHARES 2
#define max(a,b) ((a)>(b)?(a):(b))
#define parent_entity(se) ((se)->parent)
#define cfs_rq_of(se) ((se)->owner)
#define for_each_sched_entity(se) for(;(se);(se)=(se)->parent)
#define reweight_eevdf after_reweight
uint64_t __calc_prop_weight(struct cfs_rq *cfs_rq, struct sched_entity *se,
				 uint64_t weight)
{
	weight *= se->load.weight;
	if (parent_entity(se))
		weight /= cfs_rq->load.weight;
	else
		weight /= NICE_0_LOAD;

	return max(weight, MIN_SHARES);
}
static void reweight_curr_eevdf(struct cfs_rq *cfs_rq)
{
	struct sched_entity *se = cfs_rq->curr;
	uint64_t weight = NICE_0_LOAD;

	if (!se || !se->on_rq || se->sched_delayed)
		return;

	for_each_sched_entity(se)
		weight = __calc_prop_weight(cfs_rq_of(se), se, weight);

	reweight_eevdf(cfs_rq, cfs_rq->curr, weight, true);
}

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
