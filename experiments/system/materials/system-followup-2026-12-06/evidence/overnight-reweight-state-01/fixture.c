
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
typedef uint64_t u64;typedef int64_t s64;
struct load_weight{unsigned long weight;};
struct sched_entity{struct load_weight h_load;s64 vlag;u64 deadline,vruntime,vprot;bool rel_deadline;};
struct cfs_rq{struct sched_entity *curr;u64 avruntime;unsigned h_nr_queued;};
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
rescale_entity(struct sched_entity *se, unsigned long weight, bool rel_vprot)
{
	long old_weight = se->h_load.weight;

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
			   unsigned long weight, bool on_rq)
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
			   unsigned long weight, bool on_rq)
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

int main(void){
 const char *names[]={"current-unprotected-down","current-protected-down","current-unprotected-up","current-same-weight","noncurrent-unprotected-down","offqueue-down","current-old-protection-expired"};
 for(int i=0;i<7;i++)for(int variant=0;variant<2;variant++){
  struct sched_entity se={.h_load={1024},.vlag=100,.deadline=1100,.vruntime=900,.vprot=i==1?950:i==6?850:900,.rel_deadline=false};
  bool current=i!=4,on_rq=i!=5;unsigned long weight=i==2?2048:i==3?1024:512;
  struct cfs_rq rq={.curr=current?&se:NULL,.avruntime=1000,.h_nr_queued=2};dequeues=enqueues=0;
  (variant?after_reweight:before_reweight)(&rq,&se,weight,on_rq);
  u64 expected_runtime=i==2?950:(i==3||i==5)?900:800;
  u64 expected_protection=i==1?900:i==6?(variant?800:850):900;
  if(variant && current && on_rq && i!=1 && i!=3)expected_protection=expected_runtime;
  CHECK(se.vruntime==expected_runtime && se.vprot==expected_protection && rq.h_nr_queued==2);
  CHECK(dequeues==(i==4) && enqueues==(i==4));
  printf("{\"case\":\"%s\",\"version\":\"%s\",\"weight\":%lu,\"vruntime\":%llu,\"vprot\":%llu,\"protected\":%d,\"deadline\":%llu,\"vlag\":%lld,\"dequeues\":%d,\"enqueues\":%d}\n",names[i],variant?"after-0151":"before-0151",se.h_load.weight,(unsigned long long)se.vruntime,(unsigned long long)se.vprot,protect_slice(&se),(unsigned long long)se.deadline,(long long)se.vlag,dequeues,enqueues);
 }
 for(int i=0;i<3;i++){
  struct sched_entity se={.vruntime=900,.vprot=i==2?900:1100};bool donor=i!=1;
  if(donor)cancel_protect_slice(&se);
  CHECK(se.vprot==(i==1?1100:900));
  printf("{\"case\":\"donor-cancel-%d\",\"donor\":%d,\"vprot\":%llu,\"protected\":%d}\n",i,donor,(unsigned long long)se.vprot,protect_slice(&se));
 }
 return 0;
}
