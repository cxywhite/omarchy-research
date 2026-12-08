unsigned long __calc_prop_weight(struct cfs_rq *cfs_rq, struct sched_entity *se,
				 unsigned long weight)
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
	unsigned long weight = NICE_0_LOAD;

	if (!se || !se->on_rq || se->sched_delayed)
		return;

	for_each_sched_entity(se)
		weight = __calc_prop_weight(cfs_rq_of(se), se, weight);

	reweight_eevdf(cfs_rq, cfs_rq->curr, weight, true);
}