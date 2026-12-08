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